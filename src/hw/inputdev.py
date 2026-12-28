"""evdev helpers: find keyboards and pointers, remap the Win keys.

The Win key lock changes the kernel keymap, so it works on any desktop.
The mapping returns to normal after a reboot.
"""

import fcntl
import os
import struct

from .sensors import ROOT

EVIOCGKEYCODE_V2 = 0x80284504
EVIOCSKEYCODE_V2 = 0x40284504
KEYMAP = struct.Struct("=BBHI32s")  # struct input_keymap_entry
BY_INDEX = 1

KEY_A = 30
META_KEYS = (125, 126)  # KEY_LEFTMETA, KEY_RIGHTMETA
BTN_LEFT = 0x110
BTN_TOUCH = 0x14A


def _eviocg(number, length):
    return (2 << 30) | (length << 16) | (ord("E") << 8) | number


def _has(bits, code):
    return bool(bits[code // 8] >> (code % 8) & 1)


def devices(root=ROOT, ioctl=fcntl.ioctl):
    """Yield (path, name, key_bits) for each readable event device."""
    for path in sorted((root / "dev/input").glob("event*")):
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        except OSError:
            continue
        try:
            name, bits = bytearray(256), bytearray(96)
            ioctl(fd, _eviocg(0x06, len(name)), name, True)  # EVIOCGNAME
            ioctl(fd, _eviocg(0x21, len(bits)), bits, True)  # EVIOCGBIT(EV_KEY)
        except OSError:
            continue
        finally:
            os.close(fd)
        yield path, name.split(b"\0", 1)[0].decode(errors="replace"), bits


def keyboards(root=ROOT, ioctl=fcntl.ioctl):
    return [(p, n) for p, n, bits in devices(root, ioctl) if _has(bits, KEY_A)]


def activity_sources(root=ROOT, ioctl=fcntl.ioctl):
    """Keyboards, mice and touchpads."""
    wanted = (KEY_A, BTN_LEFT, BTN_TOUCH)
    return [p for p, _, bits in devices(root, ioctl) if any(_has(bits, c) for c in wanted)]


def _set_keycode(fd, scancode, keycode, ioctl):
    ioctl(fd, EVIOCSKEYCODE_V2, KEYMAP.pack(0, len(scancode), 0, keycode, scancode))


def meta_entries(path, ioctl=fcntl.ioctl):
    """Return [{"scancode": hex, "keycode": int}] for the Win keys."""
    found = []
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    try:
        for index in range(2048):
            entry = bytearray(KEYMAP.pack(BY_INDEX, 0, index, 0, b""))
            try:
                ioctl(fd, EVIOCGKEYCODE_V2, entry, True)
            except OSError:
                break
            _, length, _, keycode, scancode = KEYMAP.unpack(entry)
            if keycode in META_KEYS:
                found.append({"scancode": scancode[:length].hex(), "keycode": keycode})
    finally:
        os.close(fd)
    return found


def set_entries(path, entries, disabled, ioctl=fcntl.ioctl):
    """Disable the given keys, or restore them to their saved keycodes."""
    fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
    try:
        for entry in entries:
            if entry["keycode"] not in META_KEYS:
                continue
            keycode = 0 if disabled else entry["keycode"]
            _set_keycode(fd, bytes.fromhex(entry["scancode"]), keycode, ioctl)
    finally:
        os.close(fd)
