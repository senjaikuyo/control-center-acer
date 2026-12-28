"""Everything the window shows and does, without Qt, so it can be tested."""

import math
import subprocess
import time

from hw import client, desktop, sensors

GIB = 1024 ** 3
TOUCHPAD_RESCAN = 30.0  # finding the touchpad takes one call per input device
SIMPLE_FLAGS = {"camera": "set_camera", "fnLock": "set_fn_lock", "winLock": "set_win_lock"}


def _safe(read):
    """A feature this machine or session lacks reads as None."""
    try:
        return read()
    except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
        return None


class Model:
    def __init__(self, root=sensors.ROOT, call=client.call, run=desktop.run,
                 storage=sensors.storage, gpu=None, clock=time.monotonic):
        self.root = root
        self.call = call
        self.run = run
        self.storage = storage
        self.clock = clock
        self.cpu_usage = sensors.CpuUsage(root)
        self.gpu = gpu or sensors.NvidiaGpu(root)
        self.cpu_name = sensors.cpu_name(root)
        self.gpu_name = sensors.nvidia_name(root)
        self._touchpads = []
        self._scanned = None

    def _touchpad_paths(self):
        if self._scanned is None or self.clock() - self._scanned >= TOUCHPAD_RESCAN:
            self._touchpads = _safe(lambda: desktop.touchpads(self.run)) or []
            self._scanned = self.clock()
        return self._touchpads

    def poll(self):
        state = {"cpuName": self.cpu_name, "gpuName": self.gpu_name}
        self._poll_sensors(state)
        self._poll_helper(state)
        self._poll_session(state)
        return state

    def _poll_sensors(self, state):
        gpu = _safe(self.gpu.reading) or {}
        memory = _safe(lambda: sensors.memory(self.root))
        disk = _safe(lambda: self.storage("/"))
        battery = _safe(lambda: sensors.battery(self.root))
        state.update(
            cpuClock=sensors.cpu_clock_mhz(self.root),
            cpuTemp=sensors.cpu_temp(self.root),
            cpuUsage=self.cpu_usage.sample(),
            gpuAsleep=gpu.get("asleep", True),
            gpuClock=gpu.get("clock_mhz"),
            gpuTemp=gpu.get("temp"),
            gpuUsage=gpu.get("usage"),
            memPercent=memory and memory["used_percent"],
            # Installed memory, a little more than what the kernel reports.
            memGB=memory and 2 * math.ceil(memory["total_bytes"] / GIB / 2),
            diskPercent=disk and disk["used_percent"],
            diskGB=disk and round(disk["total_bytes"] / GIB),
            batteryPercent=battery and battery["percent"],
            batteryStatus=battery and battery["status"],
        )

    def _poll_helper(self, state):
        try:
            status = self.call("status")
        except client.HelperError as error:
            state.update(helper=False, helperError=str(error))
            return
        settings = status.get("settings", {})
        fans = status.get("fans", [])
        keyboard = status.get("keyboard")
        charge = status.get("battery")
        saved_charge = settings.get("charge", {}).get("mode")
        sleep = settings.get("sleep_timer", {})
        state.update(
            helper=True,
            helperError="",
            fanCount=len(fans),
            fanPercent=[fan.get("percent") for fan in fans],
            fanRpm=[fan.get("rpm") for fan in fans],
            fanMode=settings.get("fan_mode", "auto"),
            fanSpeeds=settings.get("fan_speeds"),
            thermal=status.get("thermal_override", False),
            powerMode=settings.get("power_mode"),
            camera=status.get("camera"),
            fnLock=status.get("fn_lock"),
            winLock=settings.get("win_lock", False),
            chargeSupported=charge is not None,
            chargeMode=saved_charge or (charge and ("maximum" if charge["type"] == "Standard" else "custom")),
            chargeStart=charge and charge["start"],
            chargeEnd=charge and charge["end"],
            kbZones=keyboard["zones"] if keyboard else 0,
            kbColor=keyboard and keyboard["color"],
            kbLevel=keyboard and keyboard["level"],
            kbHardware=bool(keyboard and keyboard["hardware_modes"]),
            kbEffect=settings.get("keyboard", {}).get("effect", "custom"),
            sleepEnabled=sleep.get("enabled", False),
            sleepSeconds=sleep.get("seconds", 30),
        )

    def _poll_session(self, state):
        paths = self._touchpad_paths()
        screen = _safe(lambda: desktop.screen_backlight(self.root))
        keys = _safe(lambda: desktop.lock_keys(self.root)) or {}
        state.update(
            touchpad=_safe(lambda: desktop.touchpad_enabled(self.run, paths)) if paths else None,
            airplane=_safe(lambda: desktop.airplane_enabled(self.run)),
            night=_safe(lambda: desktop.night_light(self.run)),
            brightness=screen and round(screen[1] * 100 / screen[2]),
            volume=_safe(lambda: desktop.volume(self.run)),
            caps=keys.get("capslock", False),
            num=keys.get("numlock", False),
            scroll=keys.get("scrolllock", False),
        )

    def act(self, name, value):
        """Carry out one request from the window. Errors reach the caller."""
        if name == "power":
            self.call("set_power_mode", mode=value)
            desktop.sync_power_profile(value, self.run)
        elif name == "fan":
            self.call("set_fan", **value)
        elif name == "charge":
            self.call("set_charge", **value)
        elif name in SIMPLE_FLAGS:
            self.call(SIMPLE_FLAGS[name], enabled=bool(value))
        elif name == "keyboard":
            self.call("set_keyboard", **value)
        elif name == "sleep":
            self.call("set_sleep_timer", **value)
        elif name == "touchpad":
            desktop.set_touchpad(bool(value), self.run, self._touchpad_paths())
        elif name == "airplane":
            desktop.set_airplane(bool(value), self.run)
        elif name == "night":
            desktop.set_night_light(value, self.run)
        elif name == "brightness":
            desktop.set_screen_brightness(value, self.root, self.run)
        elif name == "volume":
            desktop.set_volume(value, self.run)
        else:
            raise ValueError(f"unknown action: {name}")
