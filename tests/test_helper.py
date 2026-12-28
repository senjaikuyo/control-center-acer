import json
import threading
import time

import pytest

from conftest import write
from helper.daemon import Helper, admin_group, serve
from hw import client, clevo, inputdev


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def make(tmp_path, root, ec, kbd, clock):
    def build():
        device = clevo.ClevoDevice(write(tmp_path, "tuxedo_io"), ioctl=ec)
        return Helper(device, root=root, state_path=tmp_path / "state.json",
                      clock=clock, ioctl=kbd)

    return build


def ok(helper, cmd, **params):
    reply = helper.handle({"cmd": cmd, **params})
    assert reply["ok"], reply
    return reply["data"]


def text(root, path):
    return (root / path).read_text().strip()


BATTERY = "sys/class/power_supply/BAT0"
LED = "sys/class/leds/rgb:kbd_backlight"


def test_status(make):
    data = ok(make(), "status")
    assert data["fans"] == [{"percent": 50, "temp": 55}, {"percent": 25, "temp": 45}]
    assert data["battery"] == {"type": "Standard", "start": 40, "end": 100}
    assert data["keyboard"]["level"] == 4
    assert data["camera"] is True and data["fn_lock"] is False


def test_power_mode_and_fans(make, ec):
    helper = make()
    ok(helper, "set_power_mode", mode="entertainment")
    assert ec.profile == 3
    ok(helper, "set_fan", mode="custom", speeds=[60, 30])
    assert ec.raw == [153, 76] and not ec.auto
    ok(helper, "set_fan", mode="max")
    assert ec.raw == [255, 255]
    ok(helper, "set_fan", mode="auto")
    assert ec.auto


def test_custom_fans_yield_to_heat(make, ec):
    helper = make()
    ok(helper, "set_fan", mode="custom", speeds=[30, 30])
    ec.temps = [93, 50]
    helper.tick()
    assert ec.auto and helper.thermal_override
    ec.temps = [85, 50]
    helper.tick()
    assert ec.auto
    ec.temps = [70, 50]
    helper.tick()
    assert not ec.auto and not helper.thermal_override


@pytest.mark.parametrize("request_", [
    {"cmd": "shutdown"},
    {"cmd": "set_fan", "mode": "custom", "speeds": [0, 0]},
    {"cmd": "set_fan", "mode": "custom", "speeds": "100"},
    {"cmd": "set_power_mode", "mode": "turbo"},
    {"cmd": "set_charge", "mode": "custom", "start": 80, "end": 70},
    {"cmd": "set_charge", "mode": "custom", "start": 75, "end": 80},
    {"cmd": "set_keyboard", "color": [256, 0, 0]},
    {"cmd": "set_keyboard", "effect": "wave"},
    {"cmd": "set_camera", "enabled": "no"},
    [],
])
def test_bad_requests_change_nothing(make, ec, root, request_):
    helper = make()
    assert helper.handle(request_)["ok"] is False
    assert ec.auto and ec.profile is None
    assert text(root, f"{BATTERY}/charge_type") == "Standard"
    assert not helper.state_path.exists()


def test_charge_modes(make, root):
    helper = make()
    ok(helper, "set_charge", mode="recommended")
    assert text(root, f"{BATTERY}/charge_control_start_threshold") == "70"
    assert text(root, f"{BATTERY}/charge_control_end_threshold") == "80"
    assert text(root, f"{BATTERY}/charge_type") == "Custom"
    ok(helper, "set_charge", mode="maximum")
    assert text(root, f"{BATTERY}/charge_type") == "Standard"


def test_win_lock_and_restore(make, kbd):
    helper = make()
    ok(helper, "set_win_lock", enabled=True)
    assert kbd.keymap == {0x1E: 30, 0xDB: 0}
    helper.shutdown()
    assert kbd.keymap[0xDB] == 125
    again = make()
    again.apply_saved()
    assert kbd.keymap[0xDB] == 0
    ok(again, "set_win_lock", enabled=False)
    assert kbd.keymap[0xDB] == 125


def test_keyboard_sleep_timer(make, root, clock):
    helper = make()
    ok(helper, "set_keyboard", color=[255, 0, 0], level=2)
    ok(helper, "set_sleep_timer", enabled=True, seconds=30)
    assert text(root, f"{LED}/multi_intensity") == "255 0 0"
    clock.now += 31
    helper.tick()
    assert text(root, f"{LED}/brightness") == "0"
    helper.activity()
    assert text(root, f"{LED}/brightness") == "128"
    helper.shutdown()


def test_saved_settings_return_after_restart(make, ec):
    first = make()
    ok(first, "set_power_mode", mode="quiet")
    ok(first, "set_fan", mode="custom", speeds=[80, 80])
    first.shutdown()
    assert ec.auto, "manual fans must not outlive the helper"
    ec.profile = None
    make().apply_saved()
    assert ec.profile == 0 and ec.raw == [204, 204]


def test_untouched_settings_are_not_applied(make, ec, root):
    make().apply_saved()
    assert ec.auto and ec.profile is None
    assert text(root, f"{BATTERY}/charge_type") == "Standard"


def test_corrupt_state_file_is_ignored(make, tmp_path):
    write(tmp_path, "state.json", "{broken")
    assert make().state == {}


def test_socket_round_trip(make, tmp_path):
    path = tmp_path / "run" / "helper.sock"
    helper = make()
    stop = threading.Event()
    thread = threading.Thread(target=serve, args=(helper, path, None, stop.is_set))
    thread.start()
    try:
        deadline = time.time() + 5
        while not path.exists() and time.time() < deadline:
            time.sleep(0.01)
        assert client.call("set_power_mode", path=path, mode="performance") is None
        assert client.call("status", path=path)["settings"] == {"power_mode": "performance"}
        with pytest.raises(client.HelperError, match="unknown command"):
            client.call("format_disk", path=path)
        assert path.stat().st_mode & 0o777 == 0o660
    finally:
        stop.set()
        thread.join(timeout=5)
    assert not thread.is_alive() and not path.exists()
    assert json.loads(helper.state_path.read_text())["power_mode"] == "performance"


def test_admin_group_is_wheel_or_sudo():
    def only(*names):
        def lookup(name):
            if name not in names:
                raise KeyError(name)
        return lookup

    assert admin_group(only("wheel", "sudo")) == "wheel"
    assert admin_group(only("sudo")) == "sudo"
    assert admin_group(only()) is None
