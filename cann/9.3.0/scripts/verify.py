"""Check the runtime and the exact search order even without a mounted driver."""
import importlib.util
import os
import platform
import sys
from importlib.metadata import version
from pathlib import Path

system, abi = sys.argv[1:]
release = platform.freedesktop_os_release()
assert (release["ID"], release["VERSION_ID"]) == (system, {"ubuntu": "24.04", "tencentos": "4"}[system])
python, torch, pta = {
    "313": ("3.13.16", "2.10.0+cpu", "2.10.0.post8"),
    "314": ("3.14.8", "2.13.0+cpu", "2.13.0.post1"),
}[abi]
assert platform.python_version() == python and sys.prefix == f"/usr/local/python{python}", sys.version
expected = {
    "torch": torch, "torch-npu": pta, "triton": "3.6.0", "triton-ascend": "3.6.0.post3",
    "transformer-engine": "2.17.1", "cannbot-dsl": "0.8.5",
    "hy-ops": "1.0.0", "cannbot-hy-ops": "0.1.0",
}
for name, target in expected.items():
    assert version(name) == target, (name, version(name), target)
assert importlib.util.find_spec("deep_ep") is None
for path in ("/opt/conda", "/opt/src/DeepEP", "/supply", "/wheels"):
    assert not Path(path).exists(), path

root = "/usr/local/Ascend"
home = root + "/cann-9.3.0.P251"
atb = root + "/nnal/atb/latest/atb/cxx_abi_1"
dmi = root + "/toolbox/latest/Ascend-DMI/lib64/op_models/ac_models/vendors/customize"
assert Path(root + "/cann").resolve() == Path(home)
assert os.environ["ASCEND_HOME_PATH"] == home
assert Path(atb + "/lib/libatb.so").is_file()
vendors = [home + "/opp/vendors/" + v for v in ("embgrad_nn", "hy_ops", "addmm_nn")] + [dmi]
libraries = [v + "/op_api/lib" for v in vendors] + [
    atb + "/lib", atb + "/examples", atb + "/tests/atbopstest",
    home + "/lib64", home + "/lib64/plugin/opskernel", home + "/lib64/plugin/nnengine",
    home + "/opp/built-in/op_impl/ai_core/tbe/op_tiling/lib/linux/x86_64",
    root + "/driver/lib64", root + "/driver/lib64/common", root + "/driver/lib64/driver",
    "/usr/local/dcmi", root + "/ascend-toolkit/latest/tools/aml/lib64",
    root + "/ascend-toolkit/latest/tools/aml/lib64/plugin",
]
for key, entries in {"ASCEND_CUSTOM_OPP_PATH": vendors, "LD_LIBRARY_PATH": libraries}.items():
    assert os.environ[key].split(":") == entries, (key, os.environ[key])
for directory in libraries[:4]:
    assert Path(directory, "libcust_opapi.so").is_file(), directory
print("PASS", release["PRETTY_NAME"], python, expected, "vendor and library order")
