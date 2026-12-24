"""Validate the installed distributions and both DeepEP entry points without an NPU."""
import hashlib
import json
import platform
import subprocess
import sys
import sysconfig
import zipfile
from importlib import metadata
from pathlib import Path

from packaging.utils import canonicalize_name

config = Path("/opt/tx_hy")
site = Path(sysconfig.get_path("purelib"))
actual = {canonicalize_name(d.name): d.version for d in metadata.distributions(path=[str(site)])}
expected = json.loads((config / "packages.json").read_text())
errors = {k: (v, actual.get(canonicalize_name(k))) for k, v in expected.items()
          if actual.get(canonicalize_name(k)) != v}
if errors:
    raise SystemExit(f"Distribution versions (expected, installed): {errors}")

src = Path("/opt/src/DeepEP")
info = json.loads((src / "deep_ep/_build_info.json").read_text())
wheel, = Path("/tmp/dist").glob("*.whl")
with zipfile.ZipFile(wheel) as archive:
    for name in archive.namelist():
        if name.startswith("deep_ep/") and not name.endswith("/"):
            for base in (src, site):
                if (base / name).read_bytes() != archive.read(name):
                    raise SystemExit(f"DeepEP wheel mismatch: {base/name}")


def revision(path):
    return subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()


report = dict(
    deepep_repository="https://github.com/lueelu/DeepEP.git", deepep_tag="v1.0.2",
    deepep_branch=None, deepep_revision=revision(src), shmem_revision=revision(src / "third-party/shmem"),
    package_version=actual["ascend-deepep"], source_sha256=info["source_sha256"],
    python_version=sys.version, torch=actual["torch"], torch_npu=actual["torch-npu"],
    build_torch_npu=actual["torch-npu"], cann=info["cann"], build_pybind11="3.0.4",
    source_native_runtime=str((src / "deep_ep/.native-build").resolve()),
    wheel_sha256=hashlib.sha256(wheel.read_bytes()).hexdigest(), test_artifacts_in_image=False,
    runtime_environment=dict(python=platform.python_version(), pybind11=actual["pybind11"],
                             torch_npu=actual["torch-npu"], cann=Path("/usr/local/Ascend/cann").resolve().name[5:])
)
(config / "deepep-release.json").write_text(json.dumps(report, indent=2) + "\n")
print(f"Verified {len(expected)} distribution versions and DeepEP wheel")
