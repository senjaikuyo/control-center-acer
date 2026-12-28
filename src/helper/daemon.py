#!/usr/bin/env python3
"""Root helper: the only part of the app that writes to the hardware.

It keeps the user's settings, reapplies them after boot and resume, guards
manual fan speeds against overheating and runs the keyboard sleep timer.
Input events are used only as "the user is active" and are never stored.
"""

import grp
import json
import logging
import os
import select
import signal
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hw import battery, inputdev, keyboard, sensors  # noqa: E402
from hw.client import SOCKET_PATH  # noqa: E402
from hw.clevo import FAN_MIN_PERCENT, PERF_PROFILES, ClevoDevice  # noqa: E402

STATE_PATH = Path("/var/lib/acer-control-center/state.json")
THERMAL_LIMIT = 90  # leave manual fan control at this temperature
THERMAL_RESUME = 80  # and return to it below this one
BREATHE_PERIOD = 4.0
MAX_REQUEST = 4096
COMMANDS = ("status", "set_power_mode", "set_fan", "set_charge", "set_camera",
            "set_fn_lock", "set_win_lock", "set_keyboard", "set_sleep_timer")

log = logging.getLogger("helper")


def _flag(request, name):
    value = request[name]
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be true or false")
    return value


def _number(value, low, high, name):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{name} must be a whole number from {low} to {high}")
    return value


class Helper:
    def __init__(self, device, root=sensors.ROOT, state_path=STATE_PATH,
                 clock=time.monotonic, ioctl=None):
        self.device = device
        self.root = root
        self.state_path = Path(state_path)
        self.clock = clock
        self._input_args = {"root": root, **({"ioctl": ioctl} if ioctl else {})}
        self._ioctl_args = {"ioctl": ioctl} if ioctl else {}
        self.state = self._load()
        self.thermal_override = False
        self.activity_fds = []
        self.keyboard_off = False
        self.last_activity = clock()

    # Settings file

    def _load(self):
        try:
            data = json.loads(self.state_path.read_text())
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _save(self):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.state_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.state, indent=2))
        temporary.replace(self.state_path)

    # Requests

    def handle(self, request):
        try:
            if not isinstance(request, dict) or request.get("cmd") not in COMMANDS:
                raise ValueError("unknown command")
            data = getattr(self, "cmd_" + request["cmd"])(request)
            if request["cmd"] != "status":
                self._save()
            return {"ok": True, "data": data}
        except (KeyError, TypeError, ValueError) as error:
            return {"ok": False, "error": f"bad request: {error}"}
        except OSError as error:
            return {"ok": False, "error": str(error)}

    def cmd_status(self, request):
        fans = self.device.fans()
        for fan, rpm in zip(fans, sensors.fan_rpm(self.root)):
            fan["rpm"] = rpm
        try:
            camera = self.device.webcam()
        except OSError:
            camera = None
        return {
            "fans": fans,
            "thermal_override": self.thermal_override,
            "camera": camera,
            "fn_lock": keyboard.fn_lock(self.root),
            "battery": battery.read(self.root),
            "keyboard": keyboard.read(self.root),
            "settings": {k: v for k, v in self.state.items() if k != "win_lock_saved"},
        }

    def cmd_set_power_mode(self, request):
        mode = request["mode"]
        if mode not in PERF_PROFILES:
            raise ValueError(f"unknown power mode: {mode}")
        self.device.set_performance_profile(mode)
        self.state["power_mode"] = mode

    def cmd_set_fan(self, request):
        mode = request["mode"]
        if mode not in ("auto", "max", "custom"):
            raise ValueError(f"unknown fan mode: {mode}")
        if mode == "custom":
            speeds = request["speeds"]
            if not isinstance(speeds, list) or not 1 <= len(speeds) <= 3:
                raise ValueError("speeds must list 1 to 3 fans")
            self.state["fan_speeds"] = [_number(s, FAN_MIN_PERCENT, 100, "speed") for s in speeds]
        self.state["fan_mode"] = mode
        self.thermal_override = False
        self._apply_fan()
        self._guard_temperature()

    def cmd_set_charge(self, request):
        setting = {k: request.get(k) for k in ("mode", "start", "end")}
        battery.apply(root=self.root, **setting)
        self.state["charge"] = setting

    def cmd_set_camera(self, request):
        enabled = _flag(request, "enabled")
        self.device.set_webcam(enabled)
        self.state["camera"] = enabled

    def cmd_set_fn_lock(self, request):
        enabled = _flag(request, "enabled")
        keyboard.set_fn_lock(enabled, self.root)
        self.state["fn_lock"] = enabled

    def cmd_set_win_lock(self, request):
        enabled = _flag(request, "enabled")
        self._unlock_win_keys()
        if enabled:
            self._lock_win_keys()
        self.state["win_lock"] = enabled

    def cmd_set_keyboard(self, request):
        if not keyboard.zones(self.root):
            raise OSError("no RGB keyboard backlight found")
        wanted = dict(self.state.get("keyboard", {}))
        if "color" in request:
            keyboard.set_color(request["color"], self.root)
            wanted["color"] = request["color"]
        if "level" in request:
            keyboard.raw_for_level(request["level"], self.root)
            wanted["level"] = request["level"]
        if "effect" in request:
            effect = request["effect"]
            hardware = keyboard.has_hardware_modes(self.root)
            allowed = keyboard.HARDWARE_MODES if hardware else ("custom", "breathe")
            if effect not in allowed:
                raise ValueError(f"effect must be one of: {', '.join(allowed)}")
            if hardware:
                keyboard.set_hardware_mode(effect, self.root)
            wanted["effect"] = effect
        self.state["keyboard"] = wanted
        self.keyboard_off = False
        self.last_activity = self.clock()
        self._apply_brightness()

    def cmd_set_sleep_timer(self, request):
        setting = {
            "enabled": _flag(request, "enabled"),
            "seconds": _number(request["seconds"], 5, 359999, "seconds"),
        }
        self.state["sleep_timer"] = setting
        self._watch_input(setting["enabled"])

    # Apply

    def _apply_fan(self):
        mode = self.state.get("fan_mode")
        if mode == "max":
            self.device.set_fan_percents([100] * max(1, len(self.device.fans())))
        elif mode == "custom":
            self.device.set_fan_percents(self.state["fan_speeds"])
        elif mode == "auto":
            self.device.set_fans_auto()

    def _lock_win_keys(self):
        saved = []
        try:
            for path, name in inputdev.keyboards(**self._input_args):
                entries = inputdev.meta_entries(path, **self._ioctl_args)
                if entries:
                    saved += [{"device": name, **entry} for entry in entries]
                    inputdev.set_entries(path, entries, True, **self._ioctl_args)
        finally:
            # Saved even after a partial failure, so the keys can be restored.
            self.state["win_lock_saved"] = saved
            self._save()
        if not saved:
            raise OSError("no keyboard with a Win key found")

    def _unlock_win_keys(self):
        saved = self.state.get("win_lock_saved")
        if not saved:
            return
        for path, name in inputdev.keyboards(**self._input_args):
            entries = [e for e in saved if e["device"] == name]
            if entries:
                inputdev.set_entries(path, entries, False, **self._ioctl_args)
        self.state["win_lock_saved"] = []

    def drop_input(self, fd):
        """An unplugged device stays readable forever, so stop watching it."""
        if fd in self.activity_fds:
            self.activity_fds.remove(fd)
            os.close(fd)

    def _wanted_brightness(self):
        level = self.state.get("keyboard", {}).get("level")
        return None if level is None else keyboard.raw_for_level(level, self.root)

    def _apply_brightness(self):
        value = self._wanted_brightness()
        if value is not None and not self.keyboard_off:
            keyboard.set_brightness_raw(value, self.root)

    def _watch_input(self, enabled):
        for fd in self.activity_fds:
            os.close(fd)
        self.activity_fds = []
        self.last_activity = self.clock()
        if not enabled:
            self._wake_keyboard()
            return
        for path in inputdev.activity_sources(**self._input_args):
            try:
                self.activity_fds.append(os.open(path, os.O_RDONLY | os.O_NONBLOCK))
            except OSError as error:
                log.warning("cannot watch %s: %s", path, error)

    def apply_saved(self):
        """After start and after resume. Only touches what the user has set."""
        state = dict(self.state)
        requests = []
        if "power_mode" in state:
            requests.append({"cmd": "set_power_mode", "mode": state["power_mode"]})
        if "fan_mode" in state:
            requests.append({"cmd": "set_fan", "mode": state["fan_mode"],
                             "speeds": state.get("fan_speeds")})
        if "charge" in state:
            requests.append({"cmd": "set_charge", **state["charge"]})
        for key in ("camera", "fn_lock", "win_lock"):
            if key in state:
                requests.append({"cmd": "set_" + key, "enabled": state[key]})
        if "keyboard" in state:
            requests.append({"cmd": "set_keyboard", **state["keyboard"]})
        if "sleep_timer" in state:
            requests.append({"cmd": "set_sleep_timer", **state["sleep_timer"]})
        for request in requests:
            reply = self.handle(request)
            if not reply["ok"]:
                log.warning("could not restore %s: %s", request["cmd"], reply["error"])

    # Periodic work

    def _guard_temperature(self):
        # "max" already runs at full speed, so only "custom" needs the guard.
        if self.state.get("fan_mode") != "custom":
            return
        temps = [fan["temp"] for fan in self.device.fans()]
        if not temps:
            return
        hottest = max(temps)
        if not self.thermal_override and hottest >= THERMAL_LIMIT:
            self.device.set_fans_auto()
            self.thermal_override = True
        elif self.thermal_override and hottest < THERMAL_RESUME:
            self.thermal_override = False
            self._apply_fan()

    @property
    def breathing(self):
        setting = self.state.get("keyboard", {})
        return (setting.get("effect") == "breathe" and bool(setting.get("level"))
                and not self.keyboard_off and not keyboard.has_hardware_modes(self.root))

    def activity(self):
        self.last_activity = self.clock()
        self._wake_keyboard()

    def _wake_keyboard(self):
        if self.keyboard_off:
            self.keyboard_off = False
            self._apply_brightness()

    def tick(self):
        self._guard_temperature()
        timer = self.state.get("sleep_timer", {})
        idle = self.clock() - self.last_activity
        if timer.get("enabled") and not self.keyboard_off and idle >= timer["seconds"]:
            self.keyboard_off = True
            keyboard.set_brightness_raw(0, self.root)
        if self.breathing:
            phase = (self.clock() % BREATHE_PERIOD) / BREATHE_PERIOD
            wave = 0.1 + 0.9 * (1 - abs(2 * phase - 1))
            keyboard.set_brightness_raw(round(self._wanted_brightness() * wave), self.root)

    def shutdown(self):
        """Never leave manual fans or a remapped key behind."""
        self._watch_input(False)
        if self.state.get("fan_mode") in ("custom", "max"):
            self.device.set_fans_auto()
        self._unlock_win_keys()
        self._save()


def _answer(helper, connection):
    with connection:
        connection.settimeout(0.5)
        try:
            data = b""
            while b"\n" not in data and len(data) <= MAX_REQUEST:
                chunk = connection.recv(MAX_REQUEST)
                if not chunk:
                    break
                data += chunk
            try:
                request = json.loads(data.split(b"\n", 1)[0])
            except ValueError:
                request = None
            connection.sendall(json.dumps(helper.handle(request)).encode() + b"\n")
        except OSError as error:
            log.warning("client dropped: %s", error)


def _suspended_time():
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()


def admin_group(lookup=grp.getgrnam):
    """The group that may use sudo: wheel on Arch and Fedora, sudo on Ubuntu."""
    for name in ("wheel", "sudo"):
        try:
            lookup(name)
            return name
        except KeyError:
            pass
    log.warning("no wheel or sudo group, only root can use the helper")
    return None


def serve(helper, socket_path=SOCKET_PATH, group="wheel", should_stop=lambda: False):
    path = Path(socket_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    previous = os.umask(0o117)
    try:
        server.bind(str(path))
    finally:
        os.umask(previous)
    if group:
        os.chown(path, -1, grp.getgrnam(group).gr_gid)
    server.listen(4)
    slept = _suspended_time()
    try:
        while not should_stop():
            wait = 0.1 if helper.breathing else 1.0
            ready, _, _ = select.select([server, *helper.activity_fds], [], [], wait)
            active = False
            for item in ready:
                if item is server:
                    continue
                try:
                    os.read(item, 4096)  # contents are discarded
                    active = True
                except BlockingIOError:
                    pass
                except OSError:
                    helper.drop_input(item)
            try:
                if active:
                    helper.activity()
                if server in ready:
                    _answer(helper, server.accept()[0])
                if _suspended_time() - slept > 2:
                    slept = _suspended_time()
                    helper.apply_saved()
                helper.tick()
            except OSError as error:
                log.warning("%s", error)
                time.sleep(1)
    finally:
        server.close()
        path.unlink(missing_ok=True)
        helper.shutdown()


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    stop = []
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, lambda *_: stop.append(True))
    try:
        device = ClevoDevice()
    except OSError as error:
        log.error("cannot use /dev/tuxedo_io (is tuxedo-drivers loaded?): %s", error)
        return 1
    helper = Helper(device)
    helper.apply_saved()
    serve(helper, group=admin_group(), should_stop=lambda: bool(stop))
    return 0


if __name__ == "__main__":
    sys.exit(main())
