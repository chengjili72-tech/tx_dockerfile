#!/usr/bin/env bash
# Usage: bash build.sh 313|314 /path/to/tx_1215 /path/to/inputs [tag]
set -euo pipefail
if [[ $# -lt 3 || $# -gt 4 || ! $1 =~ ^31[34]$ ]]; then
    echo "Usage: bash build.sh 313|314 PACKAGES OFFLINE_INPUTS [TAG]" >&2
    exit 2
fi
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/tenpu-build.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
python3 "$here/prepare.py" "$1" "$2" "$3" "$tmp/context"
docker build --network "${BUILD_NETWORK:-default}" --build-arg JOBS="${JOBS:-12}" \
    -t "${4:-tx_hy_tenpu:9.3.0-py$1-tencentos4-local}" "$tmp/context"
