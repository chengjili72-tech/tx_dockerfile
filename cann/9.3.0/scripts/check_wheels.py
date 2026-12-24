"""Compare installed PTA and Triton modules against their release wheels."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
import zipfile

site = Path(sysconfig.get_path("purelib"))
abi = f"cp3{sys.version_info.minor}"
for directory, module in [("/pta", "torch_npu"), ("/triton", "triton")]:
    wheel, = Path(directory).glob(f"*-{abi}-{abi}-*x86_64.whl")
    with zipfile.ZipFile(wheel) as archive:
        files = [p for p in archive.namelist() if p.startswith(module + "/") and not p.endswith("/")]
        assert files, wheel
        for name in files:
            with (site / name).open("rb") as installed, archive.open(name) as original:
                actual = hashlib.file_digest(installed, "sha256").digest()
                assert actual == hashlib.file_digest(original, "sha256").digest(), name
        print(f"PASS {module} matched {len(files)} files in {wheel.name}")

# Match the library search path used when torch loads the NPU extension.
env = os.environ.copy()
env["LD_LIBRARY_PATH"] = f'{site}/torch/lib:{site}/torch_npu/lib:' + env["LD_LIBRARY_PATH"]
count = 0
for library in (site / "torch_npu").rglob("*.so*"):
    if not library.is_file():
        continue
    with library.open("rb") as stream:
        if stream.read(4) != b"\x7fELF":
            continue
    output = subprocess.check_output(["ldd", str(library)], env=env, text=True)
    assert "not found" not in output, (library, output)
    count += 1
assert count > 0
print(f"PASS dependencies of {count} PTA libraries")
