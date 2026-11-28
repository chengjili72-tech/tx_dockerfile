"""在指定健康 NPU 上验证新增组件；设备范围由 ASCEND_RT_VISIBLE_DEVICES 设置。"""

import argparse
import importlib.metadata as metadata
import sys

import numpy as np
import torch
import torch_npu  # noqa: F401 注册 NPU 后端
import triton
import triton.language as tl


PROFILES = {
    "py312-torch214": {
        "python": (3, 12, 16),
        "torch": "2.14.0+cpu",
        "torch-npu": "2.14.0",
        "numpy": "1.26.4",
        "scipy": "1.13.1",
    },
    "py313-torch210": {
        "python": (3, 13, 16),
        "torch": "2.10.0+cpu",
        "torch-npu": "2.10.0.post7",
        "numpy": "1.26.4",
        "scipy": "1.15.1",
    },
}


@triton.jit
def vector_add(a, b, out, size: tl.constexpr, BLOCK: tl.constexpr):
    offsets = tl.program_id(0) * BLOCK + tl.arange(0, BLOCK)
    mask = offsets < size
    tl.store(out + offsets, tl.load(a + offsets, mask, 0) + tl.load(b + offsets, mask, 0), mask)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, default="py312-torch214")
    parser.add_argument("--skip-deepep", action="store_true", help="仅验证 Triton/TENPU 中间构建阶段")
    args = parser.parse_args()
    expected = dict(PROFILES[args.profile])
    assert sys.version_info[:3] == expected.pop("python"), sys.version
    for package, version in expected.items():
        assert metadata.version(package) == version, (package, metadata.version(package), version)
    assert metadata.version("triton-ascend") == "3.6.0.post2"
    assert metadata.version("transformer_engine") == "2.17.1"
    assert torch.npu.is_available(), "没有可用 NPU"
    torch.npu.set_device(0)
    print("NPU:", torch.npu.get_device_name(0), flush=True)

    matrix = np.arange(1, 17, dtype=np.float64).reshape(4, 4)
    matrix = matrix.T @ matrix + np.eye(4)
    np.testing.assert_allclose(matrix @ np.linalg.inv(matrix), np.eye(4), atol=1e-10)
    values = np.arange(33, dtype=np.float64)
    np.testing.assert_allclose(np.fft.irfft(np.fft.rfft(values), n=values.size), values, atol=1e-10)
    interop = values.astype(np.float32)
    np.testing.assert_array_equal(torch.from_numpy(interop).to("npu").cpu().numpy(), interop)
    print("PASS: NumPy 线性代数/FFT 及 NumPy-Torch-NPU 数据往返", flush=True)

    a = torch.arange(1073, dtype=torch.float32, device="npu") / 100
    b = torch.ones_like(a)
    out = torch.empty_like(a)
    vector_add[(triton.cdiv(a.numel(), 256),)](a, b, out, a.numel(), BLOCK=256)
    torch.testing.assert_close(out.cpu(), (a + b).cpu())
    print("PASS: Triton-Ascend vector_add（含尾部 mask）", flush=True)

    from transformer_engine.pytorch import RMSNorm

    eps = 1e-5
    x_cpu = torch.linspace(-2, 2, 8 * 64).reshape(8, 64).requires_grad_()
    weight_cpu = torch.linspace(0.5, 1.5, 64).requires_grad_()
    x_npu = x_cpu.detach().to("npu").requires_grad_()
    layer = RMSNorm(64, eps=eps, dtype=torch.float32, device="npu")
    with torch.no_grad():
        layer.weight.copy_(weight_cpu.detach().to("npu"))
    expected = x_cpu * torch.rsqrt(x_cpu.square().mean(-1, keepdim=True) + eps) * weight_cpu
    actual = layer(x_npu)
    torch.testing.assert_close(actual.cpu(), expected, atol=2e-4, rtol=2e-4)
    grad = torch.linspace(-1, 1, 8 * 64).reshape(8, 64)
    expected.backward(grad)
    actual.backward(grad.to("npu"))
    torch.testing.assert_close(x_npu.grad.cpu(), x_cpu.grad, atol=2e-4, rtol=2e-4)
    torch.testing.assert_close(layer.weight.grad.cpu(), weight_cpu.grad, atol=2e-4, rtol=2e-4)
    print("PASS: TransformerEngineNPU RMSNorm 前向及输入/权重梯度", flush=True)

    if not args.skip_deepep:
        # 使用包内加载器校验并预加载 wheel 携带的 SHMEM，再加载原生扩展。
        from deep_ep._native import require_native
        from deep_ep.backends.direct._native import load_native_module

        assert require_native("component verification").__name__ == "deep_ep._C"
        assert load_native_module().__name__ == "deep_ep._clos_C"
        print("PASS: DeepEP 内置 SHMEM 校验及两个原生扩展加载", flush=True)
    torch.npu.synchronize()
    packages = ["torch", "torch-npu", "triton-ascend", "transformer_engine", "numpy", "scipy"]
    if not args.skip_deepep:
        packages.append("ascend-deepep")
    for package in packages:
        print(package, metadata.version(package), flush=True)
    if not args.skip_deepep:
        print("DeepEP 多卡通信需另行运行其上游精度用例。", flush=True)


if __name__ == "__main__":
    main()
