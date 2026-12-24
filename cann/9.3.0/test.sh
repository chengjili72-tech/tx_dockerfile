#!/usr/bin/env bash
# Run the original test suite in a disposable container, against the release wheel.
set -euo pipefail
if [[ $# -ne 4 || ! $1 =~ ^31[34]$ ]]; then
    echo "Usage: bash test.sh 313|314 IMAGE PACKAGES IMAGE_TESTS" >&2
    exit 2
fi
wheels=$(realpath "$3/pta_26.3.0/pta_b090_realease")
suite=$(realpath "$4")
test -f "$suite/inside.sh"
compgen -G "$wheels/torch_npu-*cp$1-*.whl" >/dev/null
image=$(docker image inspect -f '{{.Id}}' "$2")
echo "Testing $2 ($image)"
docker run --rm --privileged --network host --shm-size 16g --ulimit memlock=-1:-1 \
    -e CHECK_CLEAN_IMAGE=1 -e ASCEND_RT_VISIBLE_DEVICES="${ASCEND_RT_VISIBLE_DEVICES:-0,1,2,3}" \
    -e OMP_NUM_THREADS=4 -e PYTHONDONTWRITEBYTECODE=1 \
    -e HCCL_NPU_SOCKET_PORT_RANGE=34200-34399 -e HCCL_HOST_SOCKET_PORT_RANGE=34400-34599 \
    -v /usr/local/Ascend/driver:/usr/local/Ascend/driver:ro \
    -v /usr/local/dcmi:/usr/local/dcmi:ro -v /usr/local/bin/npu-smi:/usr/local/bin/npu-smi:ro \
    -v "$suite:/suite:ro" -v "$wheels:/wheels:ro" "$image" -lc '
        set -eo pipefail
        grep -qx "VERSION_ID=\"4\"" /etc/os-release
        grep -qx "ID=\"tencentos\"" /etc/os-release
        bash /suite/inside.sh "$1" all
        ascend-dmi -v
        ascend-dmi -i -b
    ' bash "$1"
