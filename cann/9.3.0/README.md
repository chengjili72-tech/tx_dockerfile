# 在 TencentOS Server 4 上构建 Ascend 950 镜像

两份 Dockerfile 都从 `mirrors.tencent.com/tencentos/tencentos4:latest` 开始。阶段划分参考 [Ascend CANN Dockerfile](https://github.com/Ascend/cann-container-image/blob/main/cann/9.3.0-beta.2-310p-ubuntu22.04-py3.12/Dockerfile)。平台为 x86_64，安装 950 算子包，运行时挂载宿主机驱动。

## 构建

宿主机需要 Bash、Python 3.9+ 和 Docker，能拉取基础镜像和访问 TencentOS 软件源。构建不占用 NPU。切换到本目录后，将下面三个变量指向本地材料。示例假设仓库位于 `tx_hy_images/tx_dockerfile`。

```bash
cd cann/9.3.0
IMAGES=$(realpath ../../..)
PACKAGES=$(realpath "$IMAGES/../packages/tx_1215")
INPUTS="$IMAGES/tx_hy_dockerfiles_20261221/inputs"
TESTS="$IMAGES/image_tests_20261218"
docker pull mirrors.tencent.com/tencentos/tencentos4:latest
BUILD_NETWORK=host bash build.sh 313 "$PACKAGES" "$INPUTS" tx_hy_tenpu:9.3.0-py313-tencentos4-local
BUILD_NETWORK=host bash build.sh 314 "$PACKAGES" "$INPUTS" tx_hy_tenpu:9.3.0-py314-tencentos4-local
```

`build.sh` 按 SHA-256 清单准备临时上下文，构建结束后清理。每次约需 7 GiB 临时空间，另需 Docker 层存储。可以设置 `TMPDIR` 和 DeepEP 编译并发数 `JOBS`。只有需要宿主机联网配置时才设置 `BUILD_NETWORK=host`。若要保留上下文、调整参数或单独验证某一层，可直接执行以下命令。

```bash
ctx=$(mktemp -d)
python3 prepare.py 313 "$PACKAGES" "$INPUTS" "$ctx/context"
docker build --target cann-installer -t local/cann:313 "$ctx/context"
docker build -t local/tenpu:313 "$ctx/context"
```

构建上下文包含私有发行包，应保存在仓库外。只把配方、脚本和清单纳入版本管理。基础镜像的 latest 标签和 DNF 源会变化，需要固定基础镜像时可传入 `--build-arg BASE_IMAGE=mirrors.tencent.com/tencentos/tencentos4@sha256:...`。

## 安装包来源

`prepare.py` 只读取对应 ABI 的清单。表中 `V` 取 313 或 314。

| 组件 | 相对 PACKAGES 的目录 | 安装方式 |
|---|---|---|
| CANN 9.3.0.P251 | `cann_9.3.0_b090` | Toolkit、950 Ops、NNAL 各自独立安装 |
| Toolbox 26.3.0 | `toolbox_b090` | 独立安装，注册 DMI 算子 |
| PTA 26.3.0 B090 | `pta_26.3.0/pta_b090_realease` | 使用发行目录的原始拼写，按 CPython ABI 选 wheel |
| Triton Ascend 3.6.0.post3 | `triton_post3` | 先安装上游 Triton 3.6.0，再安装适配 wheel |
| Addmm 和 HY 补丁 | `op_pythonV` | Addmm、HY 两个 run 包和两个 Python wheel 分四层安装 |

其余输入来自独立的离线材料目录，克隆本仓库后需另行取得。无需预先加载业务镜像。

- `INPUTS/common` 包含 Miniforge、编译用 pybind11、`src.tgz` 和 `shmem-sdk.tgz`。源码包保留 TransformerEngineNPU、DeepEP 和 fmt、deep_jit、shmem 子模块的 Git 版本信息。SDK 包含 `install/shmem`，复用原环境编译的 SDK。DeepEP 在新系统中从源码构建。
- `INPUTS/V/conda` 包含显式清单指定的 Conda 包，`INPUTS/V/torch` 放 CPU PyTorch wheel，`INPUTS/V/pip` 放 Python 依赖。在准备本批材料时，antlr4-python3-runtime、llnl-hatchet 和 cp313 的 NumPy 从参考环境按单包重新封装，其余依赖使用锁定的发行包。
- `locks/common.sha256` 和 `locks/V.sha256` 列出所需文件及摘要。当前交付的 INPUTS 同时存有部分发行包副本，脚本对表中组件始终读取 PACKAGES。

## 替换组件

1. 将发行包放入上表对应目录。路径有变时修改 `prepare.py` 的来源映射。保留不同 ABI 的文件名后缀。
2. 计算新文件的 `sha256sum`，替换对应的 `locks/*.sha256` 记录。清单中的路径是构建上下文的相对路径，同一组件只保留一版。更新 `locks/V/build-info` 中对应的版本记录和 Dockerfile 的 LABEL。Python 包版本变化时同步更新 `packages.json`、`constraints.txt` 和相关检查。
3. 重新运行 `build.sh`。仅替换 HY 包时，前面的 CANN、PTA 和 DeepEP 层可以复用。更改 Python 依赖时，后续依赖它的层会重新构建。更换 DeepEP 时同步调整源码包、SDK、提交号和 `scripts/verify.py` 的发行标签。
4. 在新容器中执行下方回归。运行阶段仅从构建阶段复制安装目录和 Ascend 安装记录。不要把测试容器提交为发行镜像。

### 兼容性

- 通过 `/opt/tx_hy/cxx` 单独引入 Conda 的 libstdc++，满足 HY 和 SHMEM 所需的 GLIBCXX_3.4.32。系统默认库保留。
- cp313 的 NumPy 1.26.4 从 BLAS 请求 CBLAS 符号。对 TencentOS libblas 的私有副本增加 libcblas 依赖。以后更新 BLAS 时要重建该层。cp314 的 NumPy 自带 OpenBLAS。
- DeepEP 编译时临时安装 pybind11 3.0.4，运行环境恢复 3.0.1。CANNBotDSL 使用 Toolkit 自带版本，保留生成的 Python 绑定。
- 使用 `bash -lc` 或交互式 Bash 加载 `/opt/tx_hy/env.sh`。其他入口需显式 source 该脚本。自定义算子查找顺序为 HY、Addmm、DMI。

## 回归

测试需要宿主机驱动和四张空闲的 Ascend 950 卡，默认使用 0 至 3 卡。脚本使用特权临时容器和 host 网络，仅在可信设备上运行。测试脚本和 wheel 只读挂载，测试日志可在宿主机重定向保存。

```bash
bash test.sh 313 tx_hy_tenpu:9.3.0-py313-tencentos4-local "$PACKAGES" "$TESTS"
bash test.sh 314 tx_hy_tenpu:9.3.0-py314-tencentos4-local "$PACKAGES" "$TESTS"
```

`test.sh` 调用外部 `image_tests_20261218/inside.sh all`，核对 PTA wheel 文件、算子、Triton、图内多流、ACL、ABI、DeepEP EP2/EP4 及四卡训练，再执行 ascend-dmi。Torch 2.10.0 B090 未提供 FXRT，对应子项应显示 SKIP。

## 本地验证记录

2026-12-22 在 Ascend 950 PR 的 0–3 卡上完成两份配方的构建和回归。基础镜像摘要为 `sha256:73fe553d434d7ffc623eb40a45f4587b47956e0fcd0fe5c10b18521d3b280482`。两套均通过 85 个发行包版本检查、PTA wheel 比对、HY 算子、Triton、两组多流各 100 次、四卡 ACL、DeepEP EP2 和 EP4、30 步四卡模型训练及 ascend-dmi 26.3.0。两套训练的最终 loss 均为 0.00629113。两套 #6519 ABI 检查均通过，FXRT 子项在 3.14 通过，在 3.13 按上述条件跳过。
