# tx_dockerfile

用于维护昇腾（Ascend）容器镜像的 Dockerfile、构建说明及验证记录。

## 镜像配置

| Dockerfile 文件名 | CANN / 设备系列 | 系统 | Python | PyTorch | torch-npu |
| --- | --- | --- | --- | --- | --- |
| `9.2.2-950-ubuntu22.04-py3.12-torch2.14` | 9.2.2 / 950 | Ubuntu 22.04 | 3.12.16 | 2.14.0+cpu | 2.14.0 |

配置中的 950 为上游算子包系列；实际硬件及驱动兼容性仍需在目标设备上验证。当前未发布镜像。

## 上游来源与扩展

基础文件来自 [Ascend/cann-container-image](https://github.com/Ascend/cann-container-image/blob/9f44e16e6b6dd58dee6d85a436dede7f7b6594c7/cann/9.2.2-950-ubuntu22.04-py3.12/Dockerfile)，对应文件最近一次修改的提交为 `9f44e16e6b6dd58dee6d85a436dede7f7b6594c7`，保留上游 Apache-2.0 许可证，见 [LICENSE](LICENSE)。

保留上游 Dockerfile 格式，当前在文件末尾追加：

```dockerfile
# Note: Install PyTorch CPU and torch-npu
RUN pip3 install --no-cache-dir torch==2.14.0+cpu --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir torch-npu==2.14.0 --extra-index-url https://ascend.devcloud.huaweicloud.com/pypi/simple/
```

后续组件继续在该 Dockerfile 末尾追加安装步骤。

## 命名约定

Dockerfile 直接存放在仓库根目录，文件名采用：

```text
<CANN版本>-<设备系列>-<系统及版本>-py<Python主次版本>-torch<PyTorch主次版本>
```

例如 `9.2.2-950-ubuntu22.04-py3.12-torch2.14`。需要区分其它组件版本时，继续在文件名末尾追加组件名及版本。

## 构建

在仓库根目录执行，下面为 x86_64 主机的构建示例：

```bash
docker build \
    --build-arg TARGETPLATFORM=linux/amd64 \
    -f 9.2.2-950-ubuntu22.04-py3.12-torch2.14 \
    -t tx_dockerfile:9.2.2-950-ubuntu22.04-py3.12-torch2.14 \
    .
```

ARM64 主机将 `TARGETPLATFORM` 改为 `linux/arm64`，基础镜像和构建主机架构需保持匹配。跨架构构建需另外配置 Buildx 和模拟器。

可通过 `--build-arg BASE_IMAGE=<基础镜像地址>` 替换基础镜像。构建依赖 Ubuntu 软件源、Python 源码、CANN 安装包和 Python 软件源的网络访问；本机如需代理，可额外传入 `--network=host --build-arg http_proxy --build-arg https_proxy`。

## 验证

当前验证记录（2026-11-28，linux/amd64）：

- 上游原文前缀逐字校验通过，仅在末尾追加安装步骤；13 个 `RUN` 指令通过 Bash 语法检查。
- 完整 Docker 镜像构建通过，Python 3.12.16、`torch==2.14.0+cpu`、`torch-npu==2.14.0` 版本检查通过。
- 通过上游默认 ENTRYPOINT 启动容器，`torch` / `torch_npu` 导入及 CPU 张量运算通过；`torch.version.cuda is None`。
- 构建时使用本机代理和 host 网络，保留所有上游下载地址。
- `pip check` 仍报告上游工具缺失依赖和 `mindstudio-kl` 的 NumPy 版本冲突，详见下表。按当前维护约定暂不处理，保留上游安装结果；构建、导入及 CPU/NPU 运算验证已通过。
- NPU 复测通过：0、3、5、6、7 号卡均识别为 `Ascend950PR_957b`，分别完成数据传输、加法、16×16 矩阵乘法和同步检查，计算结果与 CPU 对照一致。每次用 `ASCEND_RT_VISIBLE_DEVICES=<卡号>` 限定一张卡，进程内使用 `npu:0`。
- 本机普通设备映射容器返回 `Device or resource busy` / DCMI `-8020`；使用临时 `--privileged` 测试容器和只读驱动挂载后可正常访问健康卡。此前 `NPU available: False` 不能作为所有卡均不可用或镜像不兼容的结论。
- 健康查询结果：0、3、5、6、7 号卡为 OK，2 号卡有 `80F78009` 告警，1、4 号卡查询超时；告警和超时卡未执行运算测试。
- ARM64 构建尚未测试。镜像仅在本地构建，未上传镜像仓库。

本次构建的镜像 ID：`sha256:f6caa770902e99cba596764dcd77dac5d04fb058e9cc8c1efb30cc36d7d4275d`。

### 上游依赖检查问题

| 组件 | `pip check` 检出的依赖问题 |
| --- | --- |
| cann-ops-nn 1.0.1 | 缺少 ninja |
| cannsim 0.1.0 | 缺少 plotly |
| mindstudio-kpp 26.2.0 | 缺少 pandas、plotly |
| ms-service-profiler 26.0.0 | 缺少 loguru、matplotlib、msguard、opentelemetry-exporter-otlp-proto-grpc、opentelemetry-exporter-otlp-proto-http、packaging、pandas、pydantic |
| msboost 26.2.0 | 缺少 colorlog、pydantic |
| mindstudio-kl 26.2.0 | 要求 numpy<=1.26.4，实际为 2.5.5 |

NumPy 冲突的具体约束：

| 已安装组件 | 声明的 NumPy 依赖 | 当前 NumPy 2.5.5 是否满足 |
| --- | --- | --- |
| mindstudio-kl 26.2.0 | numpy<=1.26.4 | 不满足 |
| scipy 1.18.1 | numpy>=2.0.0,<2.8 | 满足 |

两个组件的 NumPy 版本范围没有交集。上游未固定 `numpy` 和 `scipy` 的版本，本次安装得到上述组合；仅将 NumPy 降至 1.26.4 会进一步违反 SciPy 1.18.1 的依赖要求。当前明确接受并忽略这一冲突，不调整 NumPy/SciPy 版本。

以上问题不影响本次已通过的 torch / torch-npu 导入、CPU 及 NPU 运算测试，但相关 CANN 工具的功能尚未验证。按当前维护约定，缺失依赖暂不补装。Dockerfile 保留上游原文，只在末尾追加指定的 torch/torch-npu 安装命令；后续组件继续从文件末尾添加。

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
