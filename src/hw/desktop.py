"""KDE Plasma, GNOME and session features. Runs as the user, never as root."""

import json
import os
import shutil
import subprocess

from .sensors import ROOT, read_int


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=5, check=True).stdout.strip()


def gnome():
    return "GNOME" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper().split(":")


def _kde_tool(name):
    """Plasma 5 ships kwriteconfig5, Plasma 6 ships kwriteconfig6."""
    if not shutil.which(f"{name}6") and shutil.which(f"{name}5"):
        return f"{name}5"
    return f"{name}6"


# Blue light filter: KWin or GNOME Night Light, slider 0 to 10.

DAY_KELVIN = 6500
KELVIN_PER_STEP = 300
_GNOME_NIGHT = "org.gnome.settings-daemon.plugins.color"


def set_night_light(level, run=run):
    level = max(0, min(10, int(level)))
    kelvin = str(DAY_KELVIN - level * KELVIN_PER_STEP)
    if gnome():
        def write(key, value):
            run("gsettings", "set", _GNOME_NIGHT, f"night-light-{key}", value)

        if level:
            # A schedule from 0 to 24 keeps it on all day.
            write("schedule-automatic", "false")
            write("schedule-from", "0.0")
            write("schedule-to", "24.0")
            write("temperature", kelvin)
        write("enabled", "true" if level else "false")
        return

    tool = _kde_tool("kwriteconfig")
    notify = ["--notify"] if tool.endswith("6") else []  # Plasma 5 has no such option

    def write(key, *value):
        run(tool, "--file", "kwinrc", "--group", "NightColor", "--key", key, *notify, *value)

    if level:
        write("Mode", "Constant")
        write("NightTemperature", kelvin)
    write("Active", "--type", "bool", "true" if level else "false")
    if not notify:
        _tell_kwin(run, "NightColor", ["Active", "Mode", "NightTemperature"])


def _tell_kwin(run, group, keys):
    """Send the change signal KWin listens for, the one Plasma 6 sends itself."""
    encoded = []
    for key in keys:
        encoded += [str(len(key)), *map(str, key.encode())]
    run("busctl", "--user", "emit", "/kwinrc", "org.kde.kconfig.notify", "ConfigChanged",
        "a{saay}", "1", group, str(len(keys)), *encoded)


def night_light(run=run):
    if gnome():
        def read(key, default):
            return run("gsettings", "get", _GNOME_NIGHT, key)

        enabled, temperature = "night-light-enabled", "night-light-temperature"
    else:
        def read(key, default):
            return run(_kde_tool("kreadconfig"), "--file", "kwinrc", "--group", "NightColor",
                       "--key", key, "--default", default)

        enabled, temperature = "Active", "NightTemperature"
    if read(enabled, "false") != "true":
        return 0
    kelvin = int(read(temperature, "4500").split()[-1])  # GNOME prints "uint32 4500"
    return max(0, min(10, round((DAY_KELVIN - kelvin) / KELVIN_PER_STEP)))


# Touchpad: KWin input device objects (Plasma on Wayland), or the GNOME setting.

_GNOME_PAD = "org.gnome.desktop.peripherals.touchpad"
_KWIN = "org.kde.KWin"
_INPUT = "/org/kde/KWin/InputDevice"


def _property(path, interface, name, run):
    out = run("busctl", "--user", "--json=short", "get-property", _KWIN, path, interface, name)
    return json.loads(out)["data"]


def touchpads(run=run):
    if gnome():
        run("gsettings", "get", _GNOME_PAD, "send-events")  # fails without the setting
        return [_GNOME_PAD]  # one switch for all touchpads
    names = _property(_INPUT, "org.kde.KWin.InputDeviceManager", "devicesSysNames", run)
    return [f"{_INPUT}/{n}" for n in names
            if _property(f"{_INPUT}/{n}", "org.kde.KWin.InputDevice", "touchpad", run)]


def touchpad_enabled(run=run, paths=None):
    found = touchpads(run) if paths is None else paths
    if not found:
        return None
    if gnome():
        return run("gsettings", "get", _GNOME_PAD, "send-events") != "'disabled'"
    return all(_property(p, "org.kde.KWin.InputDevice", "enabled", run) for p in found)


def set_touchpad(enabled, run=run, paths=None):
    if gnome():
        run("gsettings", "set", _GNOME_PAD, "send-events", "enabled" if enabled else "disabled")
        return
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
