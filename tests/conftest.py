"""Fake hardware: a sysfs tree on disk and ioctl stand-ins for the drivers."""

import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from hw import clevo, inputdev  # noqa: E402


@pytest.fixture(autouse=True)
def plasma(monkeypatch):
    """The desktop of the machine running the tests must not change them."""
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")


class FakeEc:
    """Answers the tuxedo_io requests the way the driver does."""

    def __init__(self):
        self.raw = [128, 64]
        self.temps = [55, 45]
        self.auto = True
        self.profile = None
        self.camera = 1

    def __call__(self, fd, request, arg, mutate=False):
        def reply(value):
            arg[:4] = struct.pack("=i", value)

        value = None if mutate else struct.unpack("=I", arg)[0]
        if request == clevo.R_HWCHECK_CL:
            reply(1)
        elif request in clevo.R_CL_FANINFO:
            index = clevo.R_CL_FANINFO.index(request)
            present = index < len(self.raw)
            reply(self.raw[index] | self.temps[index] << 16 if present else 0)
        elif request == clevo.W_CL_FANSPEED:
            self.raw = [value >> (8 * i) & 0xFF for i in range(len(self.raw))]
            self.auto = False
        elif request == clevo.W_CL_FANAUTO:
            self.auto = True
        elif request == clevo.W_CL_PERF_PROFILE:
            self.profile = value
        elif request == clevo.R_CL_WEBCAM_SW:
            reply(self.camera)
        elif request == clevo.W_CL_WEBCAM_SW:
            self.camera = value
        else:
            raise OSError("unknown request")


class FakeKeyboard:
    """One evdev keyboard with an A key and a left Win key."""

    def __init__(self):
        self.keymap = {0x1E: 30, 0xDB: 125}

    def __call__(self, fd, request, arg, mutate=False):
        if request == inputdev.EVIOCGKEYCODE_V2:
            _, _, index, _, _ = inputdev.KEYMAP.unpack(arg)
            entries = sorted(self.keymap.items())
            if index >= len(entries):
                raise OSError("end of keymap")
            scancode, keycode = entries[index]
            arg[:] = inputdev.KEYMAP.pack(0, 4, index, keycode, struct.pack("=I", scancode))
        elif request == inputdev.EVIOCSKEYCODE_V2:
            _, length, _, keycode, scancode = inputdev.KEYMAP.unpack(arg)
            self.keymap[int.from_bytes(scancode[:length], sys.byteorder)] = keycode
        elif request & 0xFF == 0x06:  # EVIOCGNAME
            arg[:8] = b"AT kbd\0\0"
        else:  # EVIOCGBIT(EV_KEY)
            for code in (30, 125):
                arg[code // 8] |= 1 << (code % 8)


def write(root, path, text=""):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    return target


@pytest.fixture
def root(tmp_path):
    led = "sys/class/leds/rgb:kbd_backlight"
    write(tmp_path, f"{led}/multi_index", "red green blue\n")
    write(tmp_path, f"{led}/multi_intensity", "255 255 255\n")
    write(tmp_path, f"{led}/brightness", "255\n")
    write(tmp_path, f"{led}/max_brightness", "255\n")
    battery = "sys/class/power_supply/BAT0"
    write(tmp_path, f"{battery}/capacity", "72\n")
    write(tmp_path, f"{battery}/status", "Charging\n")
    write(tmp_path, f"{battery}/charge_type", "Standard\n")
    write(tmp_path, f"{battery}/charge_control_start_threshold", "40\n")
    write(tmp_path, f"{battery}/charge_control_end_threshold", "100\n")
    write(tmp_path, "sys/devices/platform/tuxedo_keyboard/fn_lock", "0\n")
    write(tmp_path, "dev/input/event0")
    return tmp_path


@pytest.fixture
def ec():
    return FakeEc()


@pytest.fixture
def kbd():
    return FakeKeyboard()
