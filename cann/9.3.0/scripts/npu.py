"""Run an actual Triton kernel, an HY operator and a TENPU training step."""
import torch
import torch_npu
import triton
import triton.language as tl
import transformer_engine.pytorch as te
import hy_ops
import hy_ops.ops


@triton.jit
def vector_add(x, y, out, block: tl.constexpr):
    i = tl.program_id(0) * block + tl.arange(0, block)
    tl.store(out + i, tl.load(x + i) + tl.load(y + i))


assert torch.npu.device_count() == 1
torch.npu.set_device(0)
print(torch.npu.get_device_name())
torch.manual_seed(950)
x = torch.randn(64, 128)
y = torch.randn_like(x)
a, b = x.npu(), y.npu()
out = torch.empty_like(a)
vector_add[(8,)](a, b, out, 1024)
torch.testing.assert_close(out.cpu(), x + y)
print("PASS Triton-Ascend")

q = torch.randn(64, 32, 128).bfloat16()
k = torch.randn(256, 128).bfloat16()
weights = torch.randn(64, 32) * 0.01
starts = torch.zeros(64, dtype=torch.int32, device="npu")
ends = torch.full_like(starts, 256)
q_starts = torch.zeros(256, dtype=torch.int32, device="npu")
q_ends = torch.full_like(q_starts, 64)
scores = hy_ops.indexer_logits_fwd(q.npu(), k.npu(), weights.npu(), starts, ends, q_starts, q_ends, 0)
reference = ((q.float() @ k.float().T).relu() * weights.unsqueeze(-1)).sum(1)
torch.testing.assert_close(scores.cpu(), reference, atol=1e-5, rtol=1e-4)
print("PASS HY indexer")

cpu = torch.nn.LayerNorm(128, eps=1e-5)
npu = te.LayerNorm(128, eps=1e-5, device="npu", dtype=torch.float32)
optimizer = torch.optim.SGD(npu.parameters(), lr=0.01)
ref = cpu(x.requires_grad_())
actual = npu(a.requires_grad_())
ref.backward(y)
actual.backward(b)
for got, want in [(actual, ref), (a.grad, x.grad), (npu.weight.grad, cpu.weight.grad),
                  (npu.bias.grad, cpu.bias.grad)]:
    torch.testing.assert_close(got.cpu(), want, rtol=1e-4, atol=1e-4)
optimizer.step()
torch.testing.assert_close(npu.weight.cpu(), cpu.weight - 0.01 * cpu.weight.grad, rtol=1e-4, atol=1e-4)
print("PASS TENPU LayerNorm forward, backward and SGD")
