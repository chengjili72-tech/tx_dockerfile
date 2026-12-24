"""Stage one verified x86_64 build context outside the repository."""
import argparse
import hashlib
from pathlib import Path
import shutil

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("os", choices=["ubuntu", "tencentos"])
parser.add_argument("abi", choices=["313", "314"])
parser.add_argument("packages", type=Path, help="tx_1215")
parser.add_argument("output", type=Path, help="new directory outside the repository")
parser.add_argument("--rebuilt", type=Path, help="TencentOS GCC 12 operator packages")
args = parser.parse_args()
out = args.output.resolve()
if out.is_relative_to(root.parents[1]):
    parser.error("Keep private installers outside the repository")
if args.os == "tencentos" and not args.rebuilt:
    parser.error("TencentOS requires --rebuilt")
out.mkdir(mode=0o700, parents=True, exist_ok=False)


def stage(manifest, target):
    folder = out / target
    folder.mkdir()
    for line in (root / "locks" / (manifest + ".sha256")).read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if Path(name).name != name:
            raise ValueError(name)
        if target == "common":
            subdir = "toolbox_b090" if name.startswith("Ascend-mindx") else "cann_9.3.0_b090"
            src = args.packages / subdir / name
        elif args.os == "tencentos":
            src = args.rebuilt / args.abi / name
        else:
            subdir = "1222_embedding_grad" if "embgrad" in name else "op_python" + args.abi
            src = args.packages / subdir / name
        dst = folder / name
        shutil.copyfile(src, dst)
        sha = hashlib.sha256()
        with dst.open("rb") as stream:
            for block in iter(lambda: stream.read(4 << 20), b""):
                sha.update(block)
        if sha.hexdigest() != digest:
            raise ValueError(f"SHA256 mismatch: {src}")
        print(f"Verified {src}", flush=True)


stage("common", "common")
stage(args.os + args.abi, "ops")
platform = {"ubuntu": "ubuntu24.04", "tencentos": "tlinux4.6"}[args.os]
recipe, = root.glob(f"9.3.0-950-{platform}-py3.{args.abi[1:]}-torch*")
shutil.copyfile(recipe, out / "Dockerfile")
