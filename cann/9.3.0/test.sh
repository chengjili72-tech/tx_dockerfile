#!/usr/bin/env bash
# Usage: bash test.sh ubuntu|tencentos 313|314 [IMAGE] [check|npu]
set -euo pipefail
if [[ $# -lt 2 || $# -gt 4 || ! $1 =~ ^(ubuntu|tencentos)$ || ! $2 =~ ^31[34]$ ||
      ! ${4:-npu} =~ ^(check|npu)$ ]]; then
    echo 'Usage: bash test.sh ubuntu|tencentos 313|314 [IMAGE] [check|npu]' >&2
    exit 2
fi
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
os=$1 abi=$2
image=$(docker image inspect -f '{{.Id}}' "${3:-tx_hy_tenpu:9.3.0-$os-py$abi-local}")
echo "Testing $image ($os, cp$abi)"
checks=(-v "$here/scripts:/checks:ro" -e PYTHONDONTWRITEBYTECODE=1)
docker run --rm --network none "${checks[@]}" "$image" python /checks/verify.py "$os" "$abi"
docker run --rm --network none "${checks[@]}" "$image" bash -lc 'python /checks/verify.py "$@"' bash "$os" "$abi"
if [[ ${4:-npu} == check ]]; then exit 0; fi

packages=$(realpath "${PACKAGES:-$here/../../../../packages/tx_1215}")
pta="$packages/pta_26.3.0/pta_b090_realease"
triton="$packages/triton_post3"
if [[ -d $pta && -d $triton ]]; then
    docker run --rm --network none "${checks[@]}" \
        -v /usr/local/Ascend/driver:/usr/local/Ascend/driver:ro -v /usr/local/dcmi:/usr/local/dcmi:ro \
        -v "$pta:/pta:ro" -v "$triton:/triton:ro" "$image" python /checks/check_wheels.py
else
    echo "SKIP release wheel comparison (reference directories unavailable)"
fi
device=${ASCEND_RT_VISIBLE_DEVICES:-0}
if [[ ! $device =~ ^[0-9]+$ ]] || ! npu-smi info | grep -E "No running processes found in NPU $device " >/dev/null; then
    echo "Select one idle Ascend 950 using ASCEND_RT_VISIBLE_DEVICES (requested $device)" >&2
    exit 1
fi
echo "Using NPU $device"
docker run --rm --privileged --network host --shm-size 16g --ulimit memlock=-1:-1 \
    "${checks[@]}" -e ASCEND_RT_VISIBLE_DEVICES="$device" -e OMP_NUM_THREADS=4 \
    -e PYTEST_ADDOPTS=-pno:cacheprovider -e PYTHONWARNINGS=ignore::SyntaxWarning \
    -v /usr/local/Ascend/driver:/usr/local/Ascend/driver:ro \
    -v /usr/local/dcmi:/usr/local/dcmi:ro -v /usr/local/bin/npu-smi:/usr/local/bin/npu-smi:ro \
    --mount "type=bind,src=$packages/1222_embedding_grad,dst=/embedding,readonly" \
    --mount "type=bind,src=$packages/op_python$abi,dst=/ops,readonly" \
    "$image" bash -eo pipefail -c '
        ascend-dmi -v | tee /tmp/dmi
        grep -Fq "26.3.0" /tmp/dmi
        ascend-dmi -i -b
        python /checks/npu.py
        python /embedding/test.py | tee /tmp/embedding
        grep -Fxq "no difference in 20 repeats" /tmp/embedding
        python /ops/test_1215/addmm_NaN.py --npu | tee /tmp/addmm
        test "$(grep -c "npu_native.*CONVERGED" /tmp/addmm)" -eq 2
        python /ops/test/test_file_auto_grad/test_flash_interface.py
        python /ops/test/test_lightning_index.py
        python /ops/test/test_sparse_flash_attn.py
        python /ops/test/test_sparse_flash_attn_grad.py
    '
echo "PASS $os cp$abi NPU $device"
