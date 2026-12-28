"""Keyboard backlight and Fn lock through sysfs. Writing needs root."""

from .sensors import ROOT, read_int, read_text

LEVELS = 4
# Same order as the driver's table. The driver offers these on 3-zone RGB only.
HARDWARE_MODES = ("custom", "breathe", "cycle", "dance", "flash", "random_color", "tempo", "wave")


def zones(root=ROOT):
    return sorted((root / "sys/class/leds").glob("rgb:kbd_backlight*"))


def _platform(root):
    return root / "sys/devices/platform/tuxedo_keyboard"


def has_hardware_modes(root=ROOT):
    return (_platform(root) / "kbd_backlight_mode").exists()


def _channels(zone):
    return (read_text(zone / "multi_index") or "red green blue").split()


def set_color(rgb, root=ROOT):
    if len(rgb) != 3 or not all(isinstance(v, int) and 0 <= v <= 255 for v in rgb):
        raise ValueError(f"bad color: {rgb}")
    values = dict(zip(("red", "green", "blue"), rgb))
    for zone in zones(root):
        (zone / "multi_intensity").write_text(" ".join(str(values[c]) for c in _channels(zone)))


def max_brightness(root=ROOT):
    found = zones(root)
    return (read_int(found[0] / "max_brightness") or 0) if found else 0


def set_brightness_raw(value, root=ROOT):
    for zone in zones(root):
        (zone / "brightness").write_text(str(value))


def raw_for_level(level, root=ROOT):
    if not isinstance(level, int) or not 0 <= level <= LEVELS:
        raise ValueError(f"brightness level must be 0 to {LEVELS}")
    return round(level * max_brightness(root) / LEVELS)


def set_hardware_mode(name, root=ROOT):
    index = HARDWARE_MODES.index(name)
    (_platform(root) / "kbd_backlight_mode").write_text(str(index))


def read(root=ROOT):
    found = zones(root)
    if not found:
        return None
    zone = found[0]
    values = dict(zip(_channels(zone), (read_text(zone / "multi_intensity") or "").split()))
    top = max_brightness(root)
    return {
        "zones": len(found),
        "hardware_modes": has_hardware_modes(root),
        "color": [int(values.get(c, 0)) for c in ("red", "green", "blue")],
        "level": round((read_int(zone / "brightness") or 0) * LEVELS / top) if top else 0,
    }


def fn_lock(root=ROOT):
    """True or False, or None when the firmware has no Fn lock."""
    value = read_int(_platform(root) / "fn_lock")
    return None if value is None else bool(value)


def set_fn_lock(enabled, root=ROOT):
    path = _platform(root) / "fn_lock"
    if not path.exists():
        raise OSError("this firmware has no Fn lock")
    path.write_text("1" if enabled else "0")
