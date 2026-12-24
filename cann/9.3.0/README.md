# 构建 Ascend 950 的 CANN 9.3.0.P251 镜像

四份 Dockerfile 适用于 Linux x86_64。Ubuntu 使用 `ubuntu:24.04`，TencentOS Server 4 使用 `mirrors.tencent.com/tencentos/tencentos4:latest`。构建时从源码安装 CPython，运行时挂载宿主机驱动。镜像不包含 Conda、DeepEP 和 SHMEM。

| 参数 | Python | PyTorch | torch-npu | Ubuntu 24.04 | TencentOS Server 4 |
|---|---|---|---|---|---|
| 313 | 3.13.16 | 2.10.0+cpu | 2.10.0.post8 | [Dockerfile](9.3.0-950-ubuntu24.04-py3.13-torch2.10) | [Dockerfile](9.3.0-950-tlinux4.6-py3.13-torch2.10) |
| 314 | 3.14.8 | 2.13.0+cpu | 2.13.0.post1 | [Dockerfile](9.3.0-950-ubuntu24.04-py3.14-torch2.13) | [Dockerfile](9.3.0-950-tlinux4.6-py3.14-torch2.13) |

## 准备安装包

宿主机需要 Bash、Python 3.9+ 和 Docker。构建不占用 NPU。下列命令假定仓库位于 `tx_hy/tx_hy_images/tx_dockerfile`。在其他位置构建时，先将 `PACKAGES` 和 `REBUILT` 设为实际路径。只构建 Ubuntu 时可以省略 `REBUILT`。

```bash
cd cann/9.3.0
export PACKAGES="$(realpath ../../../../packages/tx_1215)"
export REBUILT="$(realpath ../../../tencentos4_ops_gcc12_20261222)"
```

| 组件 | 离线输入 | 内容 |
|---|---|---|
| CANN 9.3.0.P251 | `$PACKAGES/cann_9.3.0_b090` | Toolkit、950 Ops 和 NNAL 的 x86_64 安装包 |
| Ascend-DMI | `$PACKAGES/toolbox_b090` | `Ascend-mindx-toolbox_26.3.0_linux-x86_64.run` |
| Ubuntu 的 Embedding Grad | `$PACKAGES/1222_embedding_grad` | 两个 Python 版本共用一个安装包 |
| Ubuntu 的 Addmm 和 HY | `$PACKAGES/op_python313` 或 `$PACKAGES/op_python314` | 两个安装包、hy_ops 和 cannbot_hy_ops 两个 wheel |
| TencentOS 的全部算子补丁 | `$REBUILT/313` 或 `$REBUILT/314` | GCC 12.3.1 重编的三个安装包和两个 wheel |

`prepare.py` 根据 `locks/common.sha256` 和系统、Python 版本对应的清单校验这 9 个文件。TencentOS 缺少重编包时会停止构建。两个 HY wheel 都包含 `hy_ops/__init__.py`，因此安装时先装 hy_ops，再装 cannbot_hy_ops，保留 DSL 注册逻辑。

## 构建

```bash
bash build.sh ubuntu 313
bash build.sh ubuntu 314
bash build.sh tencentos 313
bash build.sh tencentos 314
```

每次构建会在 `TMPDIR` 下创建约 5.7 GiB 的临时目录，结束后自动清理。Docker 层另占空间。默认镜像标签为 `tx_hy_tenpu:9.3.0-<系统>-py<版本参数>-local`。可用 `TAG` 指定其他标签，用 `JOBS` 调整编译并发数，默认值为 24。脚本将其余参数传给 `docker build`。

构建时需要访问系统软件源、华为云 Python 镜像、PyTorch CPU 仓库、PyPI 和 GitCode。PyTorch、PTA 和 Triton-Ascend 的 wheel 都由 pip 在线下载并校验 SHA-256。PTA 和 Triton-Ascend 的摘要分别取自 `pta_26.3.0/pta_b090_realease` 和 `triton_post3` 的发行包。构建时无需这两个目录。安装顺序为 Triton 3.6.0、Triton-Ascend 3.6.0.post3、TransformerEngineNPU。TENPU 从 `26.2.0_release_v2.17` 分支构建，实际提交号保存在镜像的 `/opt/tx_hy/tenpu-commit.txt`。

在需要宿主机网络、HTTPS 代理和腾讯镜像源的环境中，可按下面的命令构建。TencentOS 省略 `UBUNTU_MIRROR`。代理从宿主机环境读取。默认的 `PIP_INDEX_URL` 和 `FRAMEWORK_INDEX` 均指向 PyPI，后者用于 PTA、Triton 和框架依赖。

```bash
BUILD_NETWORK=host bash build.sh ubuntu 313 \
    --build-arg https_proxy --build-arg HTTPS_PROXY \
    --build-arg UBUNTU_MIRROR=http://mirrors.tencent.com/ubuntu/ \
    --build-arg FRAMEWORK_INDEX=https://mirrors.tencent.com/pypi/simple
```

## 验证

在上面的目录执行命令。只检查版本和路径时使用 `check`，无需挂载驱动或算子测试文件。

```bash
bash test.sh ubuntu 313 tx_hy_tenpu:9.3.0-ubuntu-py313-local check
```

默认测试使用特权临时容器、宿主机网络和一张空闲的 Ascend 950。仅在可信环境中运行。先用 `npu-smi info` 确认卡号，再设置 `ASCEND_RT_VISIBLE_DEVICES`。脚本只读挂载驱动、DCMI 和 `PACKAGES` 下的原始测试目录。使用自定义标签时，将标签作为第三个参数传入。

```bash
export ASCEND_RT_VISIBLE_DEVICES=0
bash test.sh ubuntu 313
bash test.sh ubuntu 314
bash test.sh tencentos 313
bash test.sh tencentos 314
```

脚本先检查直接执行和登录 Shell 中的版本及环境变量。如果本地同时存在 PTA 和 Triton-Ascend 发行包目录，脚本还会逐文件比对两个模块并使用 `ldd` 检查 PTA 动态库。

单卡测试运行 Ascend-DMI 查询、Triton 加法、HY indexer、TENPU LayerNorm 前反向和 SGD 更新、Embedding Grad 重复性、Addmm 收敛性及 HY 注意力测试。全部通过后输出 `PASS <系统> cp<版本参数> NPU <卡号>`。

镜像通过 Docker `ENV` 设置算子路径，启动后可直接执行 `python`。`ASCEND_CUSTOM_OPP_PATH` 按 embgrad_nn、hy_ops、addmm_nn、Ascend-DMI 排序。`LD_LIBRARY_PATH` 的前四项依次为这四个目录的 `op_api/lib`，后面依次是 ATB、CANN、驱动、DCMI 和 AML。已有训练脚本可继续加载 `/opt/tx_hy/env.sh`。

## 2026-12-24 本地验证记录

本次构建使用上述腾讯软件源配置。四个镜像的 TENPU 提交号均为 `cdfbd5f86f5c2c8f7d025efc6d7d0fc2c75ae0cf`。基础镜像标签、TENPU 分支及未锁定的依赖可能随时间变化。下表记录本次构建的结果。

| 镜像标签（仓库名为 `tx_hy_tenpu`） | 镜像 ID | PTA 文件数 | Triton 文件数 | PTA 动态库数 |
|---|---|---:|---:|---:|
| `9.3.0-ubuntu-py313-local` | `c69ca6607f94` | 2,561 | 367 | 9 |
| `9.3.0-ubuntu-py314-local` | `419ec8ce5f36` | 2,719 | 367 | 40 |
| `9.3.0-tencentos-py313-local` | `29446d4e291e` | 2,561 | 367 | 9 |
| `9.3.0-tencentos-py314-local` | `0a3bad84db80` | 2,719 | 367 | 40 |

逐文件比对 `torch_npu/` 和 `triton/` 后未发现差异。挂载驱动后，表中所有 PTA 动态库均能解析依赖。`ASCEND_CUSTOM_OPP_PATH` 和 `LD_LIBRARY_PATH` 与对应的 2026-12-23 参考镜像完全一致。

四个镜像均通过 Ascend 950 PR 单卡回归。每个镜像的 Embedding Grad 结果连续 20 次相同，两组 Addmm 用例均收敛，5 个 Flash Attention 用例全部通过。Triton 内核、HY indexer、稀疏注意力前反向、TENPU 训练步骤和 Ascend-DMI 26.3.0 查询均通过。

### 四卡训练复测

四卡用例单独使用仓库外的 `image_tests_20261218/audit/model.py`。只在 0–3 号卡均空闲时执行。测试会检查 HCCL AllReduce、30 步 BF16 训练及四个进程的参数一致性。

```bash
model=$(realpath ../../../image_tests_20261218/audit/model.py)
image=tx_hy_tenpu:9.3.0-ubuntu-py313-local
docker run --rm --privileged --network host --shm-size 16g --ulimit memlock=-1:-1 \
    -e ASCEND_RT_VISIBLE_DEVICES=0,1,2,3 -e OMP_NUM_THREADS=4 \
    -e HCCL_NPU_SOCKET_PORT_RANGE=34200-34399 -e HCCL_HOST_SOCKET_PORT_RANGE=34400-34599 \
    -v /usr/local/Ascend/driver:/usr/local/Ascend/driver:ro -v /usr/local/dcmi:/usr/local/dcmi:ro \
    -v "$model:/model.py:ro" "$image" timeout 300 python -m torch.distributed.run \
    --standalone --nproc-per-node=4 /model.py
```

四个镜像均通过四卡训练。每次训练的平均 loss 从 7.109479 降至 0.006291，四个进程的最终参数完全一致。Ubuntu 3.13 首轮在 2 号卡的 HCCL AllReduce 初始化阶段遇到 `RunAicpuIndOpThreadInit` 异常。确认 0–3 号卡空闲后，使用相同镜像和参数复测通过。尚未确定首次失败的原因。

### 已知限制

全局 `pip check` 仍有报告。参考镜像同样缺少 affinity-bind、mindstudio-kpp、ms-service-profiler 和 msboost 声明的部分依赖，且 Toolkit 中的 `te 0.4.0` 被 pip 标记为平台不匹配。该包与本次安装的 TransformerEngineNPU 2.17.1 是两个不同的发行包。

四个镜像通过在线源安装了 NumPy 2.5.5，超出 mindstudio-kl 26.3.0 声明的 `numpy<=1.26.4`。Python 3.14 的参考镜像也有此提示。Python 3.13 的参考镜像使用单独封装的 NumPy 1.26.4。本次未验证这些辅助工具。
