# tx_dockerfile

用于维护昇腾（Ascend）容器镜像的 Dockerfile、构建说明及验证记录。

## CANN 9.3.0.P251 · Ascend 950 · x86_64

| Python | PyTorch | torch-npu B090 | Ubuntu 24.04 | TencentOS Server 4 |
|---|---|---|---|---|
| 3.13.16 | 2.10.0+cpu | 2.10.0.post8 | [Dockerfile](cann/9.3.0/9.3.0-950-ubuntu24.04-py3.13-torch2.10) | [Dockerfile](cann/9.3.0/9.3.0-950-tlinux4.6-py3.13-torch2.10) |
| 3.14.8 | 2.13.0+cpu | 2.13.0.post1 | [Dockerfile](cann/9.3.0/9.3.0-950-ubuntu24.04-py3.14-torch2.13) | [Dockerfile](cann/9.3.0/9.3.0-950-tlinux4.6-py3.14-torch2.13) |

四份配方在线安装 PTA、Triton-Ascend 3.6.0.post3 和 TENPU，离线安装 CANN、Toolbox 及三个算子补丁。构建前请查看 [9.3.0 安装包清单、构建命令和验证方法](cann/9.3.0/README.md)。9.3.0 镜像不包含 DeepEP。下文的 DeepEP 和 SHMEM 说明适用于 9.2.x。

## CANN 9.2.x 镜像配置

以下 Dockerfile 面向 Ascend 950，按 CANN 版本存放。链接指向对应的构建文件。

| 系统 | Python | PyTorch | torch-npu | CANN 9.2.2 | CANN 9.2.3 |
| --- | --- | --- | --- | --- | --- |
| Ubuntu 22.04 | 3.12.16 | 2.14.0+cpu | 2.14.0 | [Dockerfile](cann/9.2.2/9.2.2-950-ubuntu22.04-py3.12-torch2.14) | [Dockerfile](cann/9.2.3/9.2.3-950-ubuntu22.04-py3.12-torch2.14) |
| Ubuntu 22.04 | 3.13.16 | 2.10.0+cpu | 2.10.0.post7 | [Dockerfile](cann/9.2.2/9.2.2-950-ubuntu22.04-py3.13-torch2.10) | [Dockerfile](cann/9.2.3/9.2.3-950-ubuntu22.04-py3.13-torch2.10) |
| TencentOS Server 4 / update 6 | 3.13.16 | 2.10.0+cpu | 2.10.0.post7 | [Dockerfile](cann/9.2.2/9.2.2-950-tlinux4.6-py3.13-torch2.10) | [Dockerfile](cann/9.2.3/9.2.3-950-tlinux4.6-py3.13-torch2.10) |
| Ubuntu 22.04 | 3.14.10 | 2.13.0+cpu | 2.13.0 | [Dockerfile](cann/9.2.2/9.2.2-950-ubuntu22.04-py3.14-torch2.13) | [Dockerfile](cann/9.2.3/9.2.3-950-ubuntu22.04-py3.14-torch2.13) |

CANN 9.2.3 使用独立 Toolkit 包，并分别安装 950 Ops 和 NNAL。镜像运行时使用宿主机驱动。[昇腾上游 Dockerfile](https://github.com/Ascend/cann-container-image/blob/main/cann/9.2.3-950-ubuntu22.04-py3.12/Dockerfile)

## 与参考镜像的组件差异

三套 CANN 9.2.2 配方与 `ptm_2610_preview14` 的差异单独保存在[组件差异说明](docs/reference-image-differences.md)，完整缺失项及版本见 [CSV 清单](docs/reference-image-missing-components.csv)。当前仍缺参考镜像中的自定义算子、Toolbox 及部分训练生态组件，具体以该说明的镜像快照为准。

## 新增组件与在线来源

| 组件 | 版本或分支 | 在线来源 |
| --- | --- | --- |
| Triton-Ascend | 3.6.0.post2（Python 3.12/3.13），3.6.0+dev20261202（Python 3.14） | [官方发布文件](https://github.com/triton-lang/triton-ascend/releases/tag/v3.6.0.post2) · [Nightly 软件源](https://mirrors.huaweicloud.com/ascend/repos/pypi/nightly/triton-ascend/) |
| TransformerEngineNPU | 26.2.0_release_v2.17 / 2.17.1 | [GitCode 仓库](https://gitcode.com/Ascend/TransformerEngineNPU.git) |
| DeepEP | main | [lueelu/DeepEP](https://github.com/lueelu/DeepEP.git) |
| SHMEM | DeepEP 子模块锁定的提交 | [cann/shmem](https://gitcode.com/cann/shmem.git) |
| nlohmann/json | v3.11.3，SHMEM 构建依赖 | [在线镜像仓库](https://gitcode.com/GitHub_Trending/js/json.git) |

TransformerEngineNPU 分支及 DeepEP 仓库地址取自参考镜像 `mirrors.tencent.com/taiji-ptm-mirrors/ubuntu24.04-cann9.2.0-py3.13-torch2.10:ptm_2610_preview14` 的 Git 信息。所有新增组件通过在线地址安装，不复制参考镜像中的 wheel 或编译产物。

Triton wheel 按构建架构选择，Python 3.12 / x86_64 的实际地址为：

```text
https://github.com/triton-lang/triton-ascend/releases/download/v3.6.0.post2/triton_ascend-3.6.0.post2-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl
```

Python 3.12 版本按 Triton 官方依赖安装 NumPy 1.26.4、SciPy 1.13.1，并保留 `torch==2.14.0+cpu` / `torch-npu==2.14.0`。

DeepEP 主机工程和 Triton 主机辅助模块原先使用 C++17，与 torch 2.14 的 C++20 头文件要求不符。Python 3.12 / torch 2.14 配方末尾显式调整这两处主机编译设置，NPU 内核的编译设置保持上游实现；torch 2.10 配方无需此调整。

## Python 3.13 变体

两个新增文件基于当前构建文件维护，使用 Python 3.13.16、`torch==2.10.0+cpu` 和 `torch-npu==2.10.0.post7`。Triton-Ascend 保持 3.6.0.post2，TENPU 保持 `26.2.0_release_v2.17` 分支，DeepEP 保持 `lueelu/DeepEP` 的 `main` 分支。

在线 Python 源码地址为 `https://repo.huaweicloud.com/python/3.13.16/Python-3.13.16.tgz`；Triton 使用相同官方发布目录下的 `cp313-cp313` wheel。torch/torch-npu 使用上文软件源及配置表中的版本。torch 2.10 版本使用 Triton/DeepEP 上游默认的 C++17 主机编译设置，不应用 torch 2.14 的两项 C++20 调整。

TLinux 版本通过只读 SSH 检查确认参考系统为 TencentOS Server 4 / update 6，发行包为 `tencentos-release-4.6-2.tl4`，x86_64、glibc 2.38。基础镜像采用 [tencentos/tencentos4:4.6-v20261111](https://hub.docker.com/r/tencentos/tencentos4/tags)，已核对其发行包及 glibc 与参考主机一致。此文件将 APT 依赖转换为 DNF/RPM 依赖，目前限定 `linux/amd64`。

两个 Python 3.13 版本使用 NumPy 1.26.4、SciPy 1.15.1，遵循 Triton 的依赖声明。NumPy 在 PyPI 没有 cp313 wheel，因此 pip 从[官方 PyPI 源码](https://pypi.org/project/numpy/1.26.4/#files)在线构建，不复制参考镜像的 wheel。已在干净的 Python 3.13.16 环境成功构建 NumPy，并通过矩阵乘法、求逆、FFT 及广播检查。NumPy 1.26.4 的[官方支持范围](https://numpy.org/devdocs/release/1.26.4-notes.html)为 Python 3.9–3.12；此处 Python 3.13 的可用范围以实际构建及组件测试为准。两个新变体的完整镜像构建、单卡组件测试和 5/6 号卡的 EP2 通信精度/事件测试均已通过。

Python 3.13 变体验证状态：

| 变体 | 完整构建 | 单卡 NumPy/Triton/TENPU/DeepEP 加载 | DeepEP V2 EP2 精度/事件 |
| --- | --- | --- | --- |
| Ubuntu 22.04 / Python 3.13 | 通过 | 通过，3 号卡 | 通过，5/6 号卡 |
| TLinux 4.6 / Python 3.13 | 通过 | 通过，3 号卡 | 通过，5/6 号卡 |

Ubuntu 镜像 ID：`sha256:ada53d7eebfcc24e84b49a61d7e7ad7b54aec8d583d067db1b6535d962916320`。

TLinux 镜像 ID：`sha256:29733b30d607cd09ec08ed9e1eb00b079df6a80b12f84c6d6f08e2a9d26f8881`。新增变体使用 `--profile py313-torch210` 运行下文同一验证脚本；双卡测试沿用下文的 EP2 参数，分别确认两个 rank 的成功标记和进程退出码。

Python 3.13 下，CANN 自带 `te 0.4.0` 的 wheel 元数据仍标记 `cp312-cp312-linux_x86_64`，因此 `pip check` 报平台标签不匹配。该包没有登记原生扩展文件，`import te` 已通过，参考环境也带有同一标签；保留上游元数据，仅记录这一限制，未验证 TBE 工具的全部功能。它与本次安装的 `transformer_engine` 是不同组件。

## 上游来源与扩展

基础文件来自 [Ascend/cann-container-image](https://github.com/Ascend/cann-container-image/blob/9f44e16e6b6dd58dee6d85a436dede7f7b6594c7/cann/9.2.2-950-ubuntu22.04-py3.12/Dockerfile)，对应文件最近一次修改的提交为 `9f44e16e6b6dd58dee6d85a436dede7f7b6594c7`，保留上游 Apache-2.0 许可证，见 [LICENSE](LICENSE)。

保留上游 Dockerfile 格式，以下为 Python 3.12 / torch 2.14 配方末尾扩展的 torch 安装段；Python 3.13 配方使用配置表中对应版本：

```dockerfile
# Note: Install PyTorch CPU and torch-npu
RUN pip3 install --no-cache-dir torch==2.14.0+cpu --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir torch-npu==2.14.0 --extra-index-url https://ascend.devcloud.huaweicloud.com/pypi/simple/
```

该段之后依次在线安装 Triton-Ascend、TransformerEngineNPU，构建 SHMEM 和 DeepEP；仅 torch 2.14 配方应用上述 C++20 主机编译设置。后续组件继续在对应 Dockerfile 末尾追加安装步骤。

## 命名约定

Dockerfile 路径包含 CANN 版本和镜像配置。

```text
cann/<CANN版本>/<CANN版本>-<设备系列>-<系统及版本>-py<Python主次版本>-torch<PyTorch主次版本>
```

例如 `cann/9.2.3/9.2.3-950-ubuntu22.04-py3.12-torch2.14`。需要区分其它组件版本时，继续在文件名末尾追加组件名及版本。

## 构建

在 x86_64 主机上的仓库根目录执行。构建其它变体时，将 `-f` 改为配置表中的对应路径，将 `-t` 的标签改为该文件名。

```bash
docker build \
    --build-arg TARGETPLATFORM=linux/amd64 \
    -f cann/9.2.2/9.2.2-950-ubuntu22.04-py3.12-torch2.14 \
    -t tx_dockerfile:9.2.2-950-ubuntu22.04-py3.12-torch2.14 \
    .
```

Ubuntu 配方保留 `TARGETPLATFORM=linux/arm64` 构建入口，但尚未验证；基础镜像和构建主机架构需保持匹配。TLinux 配方当前限定 `linux/amd64`。跨架构构建需另外配置 Buildx 和模拟器。

可通过 `--build-arg BASE_IMAGE=<基础镜像地址>` 替换基础镜像。新增组件默认分支可分别用 `--build-arg TENPU_BRANCH=26.2.0_release_v2.17`、`--build-arg DEEPEP_BRANCH=main` 指定；需要重新获取移动分支的最新提交时，使用 `--no-cache` 避免复用旧的 clone 层。构建依赖 Ubuntu 软件源、Python 源码、CANN 安装包和 Python 软件源的网络访问；本机如需代理，可额外传入 `--network=host --build-arg http_proxy --build-arg https_proxy`。

## 验证

### CANN 9.2.3 快速验证

2026-12-07 核验了 x86_64 和 aarch64 的 Toolkit、950 Ops、NNAL 下载链接。四个新配方均完成 linux/amd64 的 Buildx 静态检查，三个 Ubuntu 配方也完成 linux/arm64 静态检查。两处 `UndefinedVar` 提示来自原有环境变量写法，检查未发现新增问题。

在 x86_64 的 Ubuntu 22.04 / Python 3.14 容器中完成了 CANN 9.2.3 独立 Toolkit 安装和 Bisheng 版本查询。950 Ops、NNAL、ATB 和 PyACL 的原始安装验证见 [PR #2](https://github.com/chengjili72-tech/tx_dockerfile/pull/2)。

CANN 9.2.2 / Python 3.14 / PyTorch 2.13 的完整构建、单卡组件测试及双卡 DeepEP V2 EP2 验证见 [PR #1](https://github.com/chengjili72-tech/tx_dockerfile/pull/1)。

### CANN 9.2.2 / Python 3.12 验证记录

验证日期为 2026-11-28，架构为 linux/amd64，设备为 Ascend950PR。

- 上游 CANN Dockerfile 前缀逐字校验通过，新增组件均在末尾追加。
- 全量镜像构建通过，保留 Python 3.12.16、`torch==2.14.0+cpu`、`torch-npu==2.14.0`。
- Triton-Ascend 3.6.0.post2：NPU 向量加法通过，包含不能整除 block 的尾部 mask。
- TransformerEngineNPU 2.17.1：RMSNorm 前向、输入梯度及权重梯度与 CPU 参考结果对照通过。
- DeepEP 0.1.0.dev5：wheel 内 SHMEM 库校验、两个原生扩展加载通过。健康的 5、6 号卡完成 V2 / EP2 / BF16 dispatch/combine 精度及事件依赖验证，两个 rank 均输出 `PUBLIC_PRECISION_PASSED`，退出码为 0；tokens=9、hidden=256、top-k=2、每 rank 4 个专家、AIV=8，显式选择 `global_clos` / UDMA 后端。
- NumPy 1.26.4、SciPy 1.13.1 版本检查通过，原 `mindstudio-kl` 的 NumPy 冲突已随 Triton 依赖调整消除。
- 本机通过临时 `--privileged` 容器及只读驱动挂载验证。普通设备映射容器此前返回 `Device or resource busy` / DCMI `-8020`，不能据此判断健康 NPU 或镜像不可用。
- 新增组件单卡测试使用健康的 3 号卡（`Ascend950PR_957b`），双卡通信使用健康的 5、6 号卡。3、5 号卡组合的 SHMEM 初始化因没有可用 EID 通信路由而失败，不能将所有健康卡组合视为均已通过通信验证。告警或查询超时的卡不参与测试；ARM64 构建尚未测试。
- `pip check` 仍报告下表所列的上游附带工具缺失依赖，暂不补装这些附带工具依赖。镜像仅在本地构建，未上传镜像仓库。

本次镜像 ID：`sha256:c1b8556462e24b94155b122f7b8c6344c785274e41b74dc52f508406c474572c`。

三套配置实际构建采用的在线源码提交一致：

| 组件 | 分支/标签 | 提交 |
| --- | --- | --- |
| TransformerEngineNPU | 26.2.0_release_v2.17 | `e4139353c7f698c780d08f65077b6fa6c51a8a49` |
| DeepEP | main | `5eab714f8cfc5efb8b550a4e35de013776514179` |
| SHMEM | DeepEP 锁定的子模块 | `7af7bf48410abca964a5edd246d243600d634b66` |

Python 3.12 / torch 2.14 配方在上述 DeepEP 主线提交上将 `CMAKE_CXX_STANDARD` 从 17 调整为 20；安装 Triton 官方 3.6.0.post2 wheel 后，将其 `triton/backends/ascend/utils.py` 中主机辅助模块的 `-std=c++17` 改为 `-std=c++20`。两项调整均显式记录在该 Dockerfile 中，Python 3.13 / torch 2.10 配方保留上游 C++17 设置。

### 尚未补装的上游工具依赖

| 组件 | 当前缺失依赖 |
| --- | --- |
| cannsim 0.1.0 | plotly |
| mindstudio-kpp 26.2.0 | plotly |
| ms-service-profiler 26.0.0 | loguru、matplotlib、msguard、opentelemetry-exporter-otlp-proto-grpc、opentelemetry-exporter-otlp-proto-http、pydantic |
| msboost 26.2.0 | colorlog、pydantic |

Triton/TENPU/DeepEP 所需的 pandas、packaging、ninja 等依赖已随本次安装提供。上表仅描述 `pip check` 的实际剩余结果，相关工具尚未做完整功能验证。

### 复现新增组件单卡验证

在仓库根目录执行，将设备号换为当前健康卡。该命令会首次编译 Triton 主机辅助模块和 NPU 内核：

```bash
docker run --rm --privileged --network host \
    -e ASCEND_RT_VISIBLE_DEVICES=3 \
    --mount type=bind,src=/usr/local/Ascend/driver,dst=/usr/local/Ascend/driver,readonly \
    --mount type=bind,src="$PWD/scripts/verify_components.py",dst=/tmp/verify_components.py,readonly \
    tx_dockerfile:9.2.2-950-ubuntu22.04-py3.12-torch2.14 \
    python3 /tmp/verify_components.py
```

该脚本检查版本、NumPy 线性代数/FFT、NumPy–Torch–NPU 数据往返、Triton 内核、TENPU RMSNorm 前后向及 DeepEP 原生库加载，不将库加载成功等同于多卡通信验证。两个 Python 3.13 变体使用对应的镜像标签，并在脚本命令末尾追加 `--profile py313-torch210`；默认配置为 `py312-torch214`。

### 复现 DeepEP 双卡通信验证

下面使用本次验证通过的 5、6 号卡组合，运行镜像内在线克隆的上游用例。两个 TCP 端口需空闲；此用例显式选择 Clos 后端，不验证自动拓扑识别。

```bash
docker run --rm --privileged --network host --shm-size=1g --ulimit memlock=-1:-1 \
    -e ASCEND_RT_VISIBLE_DEVICES=5,6 \
    --mount type=bind,src=/usr/local/Ascend/driver,dst=/usr/local/Ascend/driver,readonly \
    --mount type=bind,src=/usr/local/dcmi,dst=/usr/local/dcmi,readonly \
    tx_dockerfile:9.2.2-950-ubuntu22.04-py3.12-torch2.14 \
    timeout -k 5s 180s python3 -u /opt/src/DeepEP/tests/clos/source/test_v1_v2_shared_backend.py \
        --api v2 --public-clos --auto-policy --ep-size 2 \
        --num-tokens 9 --hidden 256 --num-topk 2 --experts-per-rank 4 \
        --num-aiv 8 --check-events \
        --dist-init-method tcp://127.0.0.1:29581 \
        --shmem-ip-port tcp://127.0.0.1:29582
```

本次验证覆盖基础包的上述路径，未测试多机、性能、FP8 通信及可选 MegaMoE/EpGmmFused 组件。

构建完成后可先验证 Python 和 CPU 版 PyTorch：

```bash
docker run --rm tx_dockerfile:9.2.2-950-ubuntu22.04-py3.12-torch2.14 \
    python3 -c 'import torch; assert torch.__version__ == "2.14.0+cpu"; assert torch.version.cuda is None; print(torch.ones(2) + 1)'
```

NPU 验证需在兼容的昇腾 950 主机上，按实际驱动环境配置设备和目录挂载；在导入 torch 前设置 `ASCEND_RT_VISIBLE_DEVICES=<健康卡号>`，然后运行：

```python
import torch
import torch_npu

assert torch.__version__ == "2.14.0+cpu"
assert torch_npu.__version__ == "2.14.0"
assert torch.npu.is_available()
x = torch.ones(2, device="npu")
assert torch.equal((x + 1).cpu(), torch.full((2,), 2.0))
print(torch.__version__, torch_npu.__version__, torch.npu.device_count())
```

## 维护要求

- 新增镜像时更新配置表、构建命令和实际验证结果。
- 记录宿主机设备型号、架构、驱动版本、构建参数和已知限制。
- 未经验证的架构与软硬件组合不列为已支持。
- 不提交令牌、密码、私钥、模型权重、大型安装包或镜像归档。
- 反馈问题时提供版本、复现命令及脱敏日志。
