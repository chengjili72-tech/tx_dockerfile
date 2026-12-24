source /opt/conda/etc/profile.d/conda.sh || return $?
conda activate hunyuan4_tenpu || return $?
source /usr/local/Ascend/ascend-toolkit/set_env.sh || return $?
source "${ASCEND_HOME_PATH:?CANN set_env.sh must set ASCEND_HOME_PATH}/share/info/ascendnpu-ir/bin/set_env.sh" || return $?
source /usr/local/Ascend/nnal/atb/set_env.sh --cxx_abi="${ATB_CXX_ABI:-1}" || return $?
source /usr/local/Ascend/toolbox/set_env.sh || return $?

# Register Toolbox operators for ascend-dmi.
DMI_VENDOR="/usr/local/Ascend/toolbox/latest/Ascend-DMI/lib64/op_models/ac_models/vendors/customize"
export ASCEND_CUSTOM_OPP_PATH="${DMI_VENDOR}"
export LD_LIBRARY_PATH="${DMI_VENDOR}/op_api/lib${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"

export LD_LIBRARY_PATH="${ASCEND_OPP_PATH}/vendors/addmm_nn/op_api/lib:${LD_LIBRARY_PATH}"
export ASCEND_CUSTOM_OPP_PATH="${ASCEND_OPP_PATH}/vendors/addmm_nn:${ASCEND_CUSTOM_OPP_PATH}"
# Register the installed HY operators.
export LD_LIBRARY_PATH="${ASCEND_OPP_PATH}/vendors/hy_ops/op_api/lib:${LD_LIBRARY_PATH}"
export ASCEND_CUSTOM_OPP_PATH="${ASCEND_OPP_PATH}/vendors/hy_ops:${ASCEND_CUSTOM_OPP_PATH}"
