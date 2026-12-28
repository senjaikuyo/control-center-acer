"""The DKMS tree made from a checkout of the driver source."""

import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "packaging" / "driver" / "dkms-tree.sh"
CHECK = "bool tuxedo_is_compatible(void) {\n\treturn dmi_check_system(list);\n}\n"


def build(tmp_path, code):
    folder = tmp_path / "checkout" / "src" / "tuxedo_compatibility_check"
    folder.mkdir(parents=True)
    (folder / "tuxedo_compatibility_check.c").write_text(code)
    target = tmp_path / "tree"
    done = subprocess.run(["bash", SCRIPT, tmp_path / "checkout", target, "demo", "1.0"])
    return done.returncode, target


def test_vendor_check_is_removed(tmp_path):
    code, target = build(tmp_path, CHECK)
    assert code == 0
    patched = (target / "tuxedo_compatibility_check" / "tuxedo_compatibility_check.c").read_text()
    assert patched.splitlines()[1] == "\treturn true;"
    conf = (target / "dkms.conf").read_text()
    assert "PACKAGE_NAME=demo" in conf and "BUILT_MODULE_NAME[4]=tuxedo_io" in conf


def test_changed_upstream_stops_the_build(tmp_path):
    code, _ = build(tmp_path, CHECK.replace("(void)", "(int strict)"))
    assert code != 0
