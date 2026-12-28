"""KDE Plasma 6 and session features. Runs as the user, never as root."""

import json
import shutil
import subprocess

from .sensors import ROOT, read_int


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=5, check=True).stdout.strip()


# Blue light filter: KWin Night Light, slider 0 to 10.

DAY_KELVIN = 6500
KELVIN_PER_STEP = 300


def set_night_light(level, run=run):
    level = max(0, min(10, int(level)))

    def write(key, *value):
        run("kwriteconfig6", "--file", "kwinrc", "--group", "NightColor",
            "--key", key, "--notify", *value)

    if level:
        write("Mode", "Constant")
        write("NightTemperature", str(DAY_KELVIN - level * KELVIN_PER_STEP))
    write("Active", "--type", "bool", "true" if level else "false")


def night_light(run=run):
    def read(key, default):
        return run("kreadconfig6", "--file", "kwinrc", "--group", "NightColor",
                   "--key", key, "--default", default)

    if read("Active", "false") != "true":
        return 0
    return max(0, min(10, round((DAY_KELVIN - int(read("NightTemperature", "4500"))) / KELVIN_PER_STEP)))


# Touchpad: KWin input device objects (Wayland session).

_KWIN = "org.kde.KWin"
_INPUT = "/org/kde/KWin/InputDevice"


def _property(path, interface, name, run):
    out = run("busctl", "--user", "--json=short", "get-property", _KWIN, path, interface, name)
    return json.loads(out)["data"]


def touchpads(run=run):
    names = _property(_INPUT, "org.kde.KWin.InputDeviceManager", "devicesSysNames", run)
    return [f"{_INPUT}/{n}" for n in names
            if _property(f"{_INPUT}/{n}", "org.kde.KWin.InputDevice", "touchpad", run)]


def touchpad_enabled(run=run, paths=None):
    found = touchpads(run) if paths is None else paths
    if not found:
        return None
    return all(_property(p, "org.kde.KWin.InputDevice", "enabled", run) for p in found)


def set_touchpad(enabled, run=run, paths=None):
    for path in touchpads(run) if paths is None else paths:
        run("busctl", "--user", "set-property", _KWIN, path, "org.kde.KWin.InputDevice",
            "enabled", "b", "true" if enabled else "false")


# Airplane mode

def airplane_enabled(run=run):
    data = json.loads(run("rfkill", "--json") or "{}")
    radios = next(iter(data.values()), [])
    return bool(radios) and all(r.get("soft") == "blocked" for r in radios)


def set_airplane(enabled, run=run):
    run("rfkill", "block" if enabled else "unblock", "all")


# Screen brightness through logind, no root needed.

def screen_backlight(root=ROOT):
    for path in sorted((root / "sys/class/backlight").glob("*")):
        current, top = read_int(path / "brightness"), read_int(path / "max_brightness")
        if current is not None and top:
            return path.name, current, top
    return None


def set_screen_brightness(percent, root=ROOT, run=run):
    found = screen_backlight(root)
    if found is None:
        raise OSError("no screen backlight found")
    name, _, top = found
    value = max(1, round(top * max(0, min(100, percent)) / 100))
    run("busctl", "call", "org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
        "org.freedesktop.login1.Session", "SetBrightness", "ssu", "backlight", name, str(value))


# Volume through PipeWire

def volume(run=run):
    return round(float(run("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@").split()[1]) * 100)


def set_volume(percent, run=run):
    run("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{max(0, min(100, int(percent)))}%")


# Caps, Num and Scroll Lock indicators

def lock_keys(root=ROOT):
    result = {}
    for key in ("capslock", "numlock", "scrolllock"):
        leds = (root / "sys/class/leds").glob(f"*::{key}")
        result[key] = any(read_int(led / "brightness") for led in leds)
    return result


# Keep power-profiles-daemon in step with the Clevo power mode.

POWER_PROFILES = {
    "performance": "performance",
    "entertainment": "balanced",
    "power_saving": "power-saver",
    "quiet": "power-saver",
}


def sync_power_profile(mode, run=run):
    """Best effort: machines without the daemon or the profile are fine."""
    if not shutil.which("powerprofilesctl"):
        return False
    try:
        run("powerprofilesctl", "set", POWER_PROFILES[mode])
    except (subprocess.SubprocessError, OSError):
        return False
    return True
