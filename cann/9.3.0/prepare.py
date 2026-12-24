"""Assemble a private Docker build context from the release and offline dependencies."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("abi", choices=["313", "314"])
parser.add_argument("packages", type=Path, help="tx_1215")
parser.add_argument("offline", type=Path, help="offline inputs directory")
parser.add_argument("output", type=Path, help="new, empty directory outside git")
args = parser.parse_args()
v = args.abi
out = args.output.resolve()
if out.is_relative_to(root.parents[1]):
    parser.error("Keep proprietary artifacts outside the repository")
out.mkdir(parents=True, exist_ok=False)

# Copy only locked files. A shared disk can also use hard links for staging.
for group, name in [("common", "common"), (v, "py")]:
    for line in (root / "locks" / (group + ".sha256")).read_text().splitlines():
        digest, rel = line.split(maxsplit=1)
        path = Path(rel)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(path)
        file = path.name
        src = args.offline / group / path
        if file.startswith("Ascend-cann-"):
            src = args.packages / "cann_9.3.0_b090" / file
        elif file.startswith("Ascend-mindx-"):
            src = args.packages / "toolbox_b090" / file
        elif file.startswith("torch_npu-"):
            src = args.packages / "pta_26.3.0/pta_b090_realease" / file
        elif file.startswith("triton_ascend-"):
            src = args.packages / "triton_post3" / file
        elif path.parts[0] == "ops":
            src = args.packages / ("op_python" + v) / file
        dst = out / name / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
        with dst.open("rb") as stream:
            sha = hashlib.sha256()
            for block in iter(lambda: stream.read(4 << 20), b""):
                sha.update(block)
        if sha.hexdigest() != digest:
            raise ValueError(f"SHA256 mismatch: {src}")
shutil.copytree(root / "locks" / v, out / "config")
shutil.copytree(root / "scripts", out / "scripts")
recipe, = root.glob(f"*-py3.{v[1:]}-torch*")
shutil.copyfile(recipe, out / "Dockerfile")
