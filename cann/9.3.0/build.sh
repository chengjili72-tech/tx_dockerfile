#!/usr/bin/env bash
# Build with a private, verified context. Extra arguments go to docker build.
set -euo pipefail
if [[ $# -lt 2 || ! $1 =~ ^(ubuntu|tencentos)$ || ! $2 =~ ^31[34]$ ]]; then
    echo 'Usage: bash build.sh ubuntu|tencentos 313|314 [docker build options...]' >&2
    exit 2
fi
os=$1 abi=$2
shift 2
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
images=$(realpath "$here/../../..")
packages=${PACKAGES:-"$images/../packages/tx_1215"}
rebuilt=${REBUILT:-"$images/tencentos4_ops_gcc12_20261222"}
tag=${TAG:-"tx_hy_tenpu:9.3.0-$os-py$abi-local"}
tmp=$(mktemp -d "${TMPDIR:-/tmp}/tenpu-build.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
python3 "$here/prepare.py" "$os" "$abi" "$packages" "$tmp/context" --rebuilt "$rebuilt"
docker build --network "${BUILD_NETWORK:-default}" --build-arg JOBS="${JOBS:-24}" \
    -t "$tag" "$@" "$tmp/context"
