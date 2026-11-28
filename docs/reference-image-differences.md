# 与 ptm_2610_preview14 参考镜像的组件差异

对比日期：2026-11-28。本文保留三套配方当前的组件差异，供后续维护和补齐使用；缺失项不表示已经完成安装。

## 对比对象与方法

参考镜像：

```text
mirrors.tencent.com/taiji-ptm-mirrors/ubuntu24.04-cann9.2.0-py3.13-torch2.10:ptm_2610_preview14
```

| 对象 | 本地镜像 ID（SHA-256） |
| --- | --- |
| 参考镜像 | `116f9f15582116765e4cf35f9e92dcb4eb69b3fd08116c22ec6dc12d1ff3f579` |
| `9.2.2-950-ubuntu22.04-py3.12-torch2.14` | `c1b8556462e24b94155b122f7b8c6344c785274e41b74dc52f508406c474572c` |
| `9.2.2-950-ubuntu22.04-py3.13-torch2.10` | `ada53d7eebfcc24e84b49a61d7e7ad7b54aec8d583d067db1b6535d962916320` |
| `9.2.2-950-tlinux4.6-py3.13-torch2.10` | `29733b30d607cd09ec08ed9e1eb00b079df6a80b12f84c6d6f08e2a9d26f8881` |

从镜像本体创建临时容器，加载各自的 CANN 环境；参考镜像另外加载 `/opt/tx_hy/env.sh`。检查 Python 发行包元数据、Ascend 安装目录、自定义算子 vendor 目录、环境变量和命令可用性。Python 包名称统一为小写，并将下划线、点归一化为连字符。

未使用已有运行容器的额外挂载目录作为镜像内容。以下结论是指定镜像 ID 的快照，不保证未来同名标签仍有相同内容；安装记录也不等于参考镜像中每个组件都已通过功能验证。

完整缺失项及参考版本见 [CSV 清单](reference-image-missing-components.csv)。CSV 同时标明三套新镜像各自的命令行工具状态，不枚举操作系统全部底层软件包差异。

## 自定义算子、Toolbox 与注册环境

| 组件 | 参考镜像内容 | 三套新镜像现状 |
| --- | --- | --- |
| HY 自定义算子 | `opp/vendors/hy_ops`，含 `libcust_opapi.so`、tiling、op proto、AICPU 等库；另有 `hy-ops==1.0.0` 发行包 | vendor 库及发行包均缺少 |
| MoE Gate TopK 自定义算子 | `opp/vendors/moe_gate_topk_transformer`，含 `libcust_opapi.so`、tiling、op proto 等库；另有 `cann-ops-transformer-moe-gate-topk==1.0.0` | vendor 库及发行包均缺少 |
| CANN Toolbox | `/usr/local/Ascend/toolbox/26.2.0`，包含 Ascend-DMI、`ascend-cert`、`ascend-log-collect.sh` | 目录及相应命令均缺少 |
| Toolbox 自带算子 | `toolbox/latest/Ascend-DMI/lib64/op_models/ac_models/vendors/customize` | 缺少 |

参考镜像在环境脚本中将上述三个 vendor 路径加入 `ASCEND_CUSTOM_OPP_PATH`，并将对应 `op_api/lib` 加入 `LD_LIBRARY_PATH`。三套新镜像未提供这些 vendor，也未注册这些自定义算子路径。后续补齐应同时核对原生库、Python 包及环境注册。

`hy-ops` 与 `cannbot-hy-ops` 的发行包元数据都声明了 `hy_ops/__init__.py`，存在命名空间重叠。此处分别保留两项安装记录，不能据此认定两套实现均独立可用。

参考镜像中的 `fast-op`、`cannbot-dsl`、`cannbot-hy-ops` 含 cp313 原生扩展或预编译资源。为 Python 3.12 / torch 2.14 配方补齐时，需要匹配目标 Python、torch、CANN 环境并验证原生库兼容性。

## 三套镜像共同缺少的 26 个 Python 发行包

| 类别 | 发行包 | 参考镜像版本 | 当前状态 |
| --- | --- | --- | --- |
| 自定义/加速算子 | `hy-ops` | `1.0.0` | 三套均缺少 |
| 自定义/加速算子 | `cann-ops-transformer-moe-gate-topk` | `1.0.0` | 三套均缺少 |
| 自定义/加速算子 | `cannbot-dsl` | `0.8.0` | 三套均缺少 |
| 自定义/加速算子 | `cannbot-hy-ops` | `0.1.0` | 三套均缺少 |
| 自定义/加速算子 | `fast-op` | `1.2.8.dev48+g0c06ab4f7` | 三套均缺少 |
| 自定义/加速算子 | `fa4-internal` | `0.4.8.dev119+g1a6a7185` | 三套均缺少 |
| 训练与模型生态 | `mbridge` | `0.15.1` | 三套均缺少 |
| 训练与模型生态 | `transformers` | `4.57.1` | 三套均缺少 |
| 训练与模型生态 | `torchvision` | `0.25.0` | 三套均缺少 |
| 训练与模型生态 | `tokenizers` | `0.22.2` | 三套均缺少 |
| 训练与模型生态 | `huggingface-hub` | `0.36.2` | 三套均缺少 |
| 训练与模型生态 | `hf-xet` | `1.7.0` | 三套均缺少 |
| 训练与模型生态 | `safetensors` | `0.8.0` | 三套均缺少 |
| 数值与配置 | `numba` | `0.68.0` | 三套均缺少 |
| 数值与配置 | `llvmlite` | `0.50.0` | 三套均缺少 |
| 数值与配置 | `omegaconf` | `2.3.1` | 三套均缺少 |
| 数值与配置 | `antlr4-python3-runtime` | `4.9.3` | 三套均缺少 |
| 辅助工具 | `orjson` | `3.13.0` | 三套均缺少 |
| 辅助工具 | `pillow` | `12.2.0` | 三套均缺少 |
| 辅助工具 | `regex` | `2026.9.29` | 三套均缺少 |
| 辅助工具 | `tqdm` | `4.70.1` | 三套均缺少 |
| 辅助工具 | `pycryptodome` | `3.24.0` | 三套均缺少 |
| 辅助工具 | `pycryptodomex` | `3.23.0` | 三套均缺少 |
| 辅助工具 | `py-spy` | `0.4.3` | 三套均缺少 |
| 辅助工具 | `pynvml` | `13.0.1` | 三套均缺少 |
| 辅助工具 | `nvidia-ml-py` | `13.615.71` | 三套均缺少 |

以上是参考镜像独有的发行包记录，与 README 中既有的 `pip check` 上游缺失依赖告警是两类清单。例如，参考镜像中也未登记的包不会进入此表。

## 系统工具差异

下表按实际命令是否可找到对比，避免将 Ubuntu 与 TLinux 的 RPM/DEB 包名、底层库改名或编译器版本差异直接当作组件缺失。

| 参考镜像已有的工具 | 两套新 Ubuntu 镜像 | 新 TLinux 镜像 |
| --- | --- | --- |
| `ascend-dmi` | 缺少 | 缺少 |
| `ip`、`ping`、`ethtool` | 缺少 | 已有 |
| `ibv_devinfo`、`ib_write_bw` | 缺少 | 缺少 |
| `sshd`、`lsof`、`dmidecode` | 缺少 | 已有 |
| `patchelf` | 缺少 | 缺少 |
| `gfortran`、`pkg-config`、`unzip` | 缺少 | 已有 |
| `conda` | 缺少，Python 从源码安装 | 缺少，Python 从源码安装 |

部分工具虽然安装在 Dockerfile 的构建阶段，但没有保留到最终运行镜像，例如 Ubuntu 的 `gfortran`、`unzip` 和 `patchelf`。`gcc`、`g++`、`ninja` 在三套新镜像中均已有，未列为缺失工具。

`npu-smi` 在本次对比的四个镜像环境 PATH 中均未找到，未列为参考镜像独有组件。参考镜像的 `/usr/local/Ascend/driver` 目录与新镜像通过宿主机挂载驱动的方式也不同；驱动及宿主机管理工具应单独核对，不直接归入上述应用组件补装清单。

## 已包含的组件与版本差异

Triton-Ascend 3.6.0.post2、TransformerEngineNPU 2.17.1、DeepEP、SHMEM、NNAL/ATB 在三套新镜像中均已有。

参考镜像名称包含 `cann9.2.0`，安装目录为 `cann-9.2.0`，但 `compiler/version.info` 的实际 `Version` 为 **9.2.1**；三套新配方使用 CANN **9.2.2**。Python 3.12 配方的 torch/torch-npu、SciPy 版本，以及 pip、pytest、Cython 等公共依赖的小版本差异，均不算组件缺失。

当前三套配方仍以 README 中记录的构建、单卡组件及双卡通信测试范围为准；本文是后续补齐组件的对比基线，不代表已覆盖参考镜像全部训练能力。
