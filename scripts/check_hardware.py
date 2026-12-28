#!/usr/bin/env python3
"""Report what this laptop supports. Reads only, changes nothing.

Run with: sudo python3 scripts/check_hardware.py
"""

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from hw import battery, inputdev, keyboard, sensors  # noqa: E402
from hw.clevo import ClevoDevice  # noqa: E402


def check(label, function):
    try:
        print(f"{label}: {function()}")
    except Exception as error:  # a report must survive any missing feature
        print(f"{label}: ERROR {error}")


def clevo_report():
    device = ClevoDevice()
    try:
        fans = device.fans()
        try:
            camera = device.webcam()
        except OSError:
            camera = "not available"
        return f"fans {fans}, camera {camera}"
    finally:
        device.close()


def win_keys():
    return [(name, len(inputdev.meta_entries(path))) for path, name in inputdev.keyboards()]


def main():
    root = sensors.ROOT
    print(f"root: {os.geteuid() == 0}")
    for field in ("sys_vendor", "product_name", "board_name", "bios_version"):
        print(f"{field}: {sensors.read_text(root / 'sys/class/dmi/id' / field)}")
    print(f"kernel: {os.uname().release}")
    modules = (sensors.read_text(root / "proc/modules") or "").split("\n")
    wanted = ("tuxedo", "clevo", "nvidia", "ec_sys", "uvcvideo")
    print("modules:", sorted(m.split()[0] for m in modules if m.startswith(wanted)))
    check("tuxedo_io", clevo_report)
    check("keyboard backlight", keyboard.read)
    check("fn lock", keyboard.fn_lock)
    check("battery", sensors.battery)
    check("flexicharger", battery.read)
    check("win keys per keyboard", win_keys)
    check("cpu", lambda: (sensors.cpu_name(), sensors.cpu_temp(), sensors.cpu_clock_mhz()))
    check("nvidia", lambda: (sensors.nvidia_name(), "asleep" if sensors.nvidia_suspended() else "awake"))
    check("fan rpm (needs: modprobe ec_sys)", sensors.fan_rpm)
    check("backlight", lambda: [p.name for p in (root / "sys/class/backlight").glob("*")])
    print("tools:", {t: bool(shutil.which(t)) for t in (
        "kwriteconfig6", "kreadconfig6", "busctl", "rfkill", "wpctl", "powerprofilesctl")})
    for service in ("tailord", "tccd"):
        active = os.system(f"systemctl is-active --quiet {service}") == 0
        print(f"{service} running: {active}")


if __name__ == "__main__":
    main()
