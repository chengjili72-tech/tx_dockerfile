#!/usr/bin/env bash
# Build for Ascend 950 without mounting a host driver or accelerator.
set -eo pipefail
source /opt/tx_hy/env.sh
cd /opt/src/DeepEP
export SHMEM_ROOT=$PWD/third-party/shmem/install/shmem
export DEEPEP_NPU_ARCH=Ascend950 CMAKE_BUILD_PARALLEL_LEVEL=${JOBS:-12}
git submodule init third-party/{fmt,deep_jit,shmem}
test "$(git rev-parse HEAD)" = "$DEEPEP_REV"
test "$(git -C third-party/shmem rev-parse HEAD)" = "$SHMEM_REV"
test -f "$SHMEM_ROOT/lib/libshmem.so"
# Only the DeepEP compiler needs 3.0.4. Restore the DSL runtime pin before packaging.
python -m pip install --no-index --no-compile --no-deps /supply/pybind11-3.0.4-*.whl
python -m pip wheel --no-build-isolation --no-index --no-deps . -w /tmp/dist
cd /tmp
python -m pip install --force-reinstall --no-index --no-compile --no-deps /tmp/dist/*.whl /supply/pip/pybind11-3.0.1-*.whl
cd /opt/src/DeepEP
test -d deep_ep/.native-build
find build -mindepth 1 -maxdepth 1 ! -name source-native -exec rm -rf {} +
rm -rf ascend_deepep.egg-info
