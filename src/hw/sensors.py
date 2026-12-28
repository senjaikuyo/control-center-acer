"""Read-only system readings.

Every function takes `root` so tests can point it at a fake filesystem.
Only fan_rpm needs root privileges.
"""

import ctypes
import os
import time
from pathlib import Path

ROOT = Path("/")


def read_text(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def read_int(path):
    try:
        return int(read_text(path))
    except (TypeError, ValueError):
        return None


def cpu_name(root=ROOT):
    for line in (read_text(root / "proc/cpuinfo") or "").splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()
    return "CPU"


def cpu_clock_mhz(root=ROOT):
    """Average current clock of all cores."""
    paths = (root / "sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq")
    values = [v for v in map(read_int, paths) if v]
    return round(sum(values) / len(values) / 1000) if values else None


def cpu_temp(root=ROOT):
    for hwmon in (root / "sys/class/hwmon").glob("hwmon*"):
        if read_text(hwmon / "name") != "coretemp":
            continue
        source = hwmon / "temp1_input"
        for label in hwmon.glob("temp*_label"):
            if read_text(label) == "Package id 0":
                source = hwmon / label.name.replace("_label", "_input")
        value = read_int(source)
        return value // 1000 if value is not None else None
    return None


class CpuUsage:
    """Percent of busy CPU time since the previous call."""

    def __init__(self, root=ROOT):
        self._path = root / "proc/stat"
        self._last = None

    def sample(self):
        line = (read_text(self._path) or "").split("\n", 1)[0].split()
        if len(line) < 6:
            return None
        ticks = [int(v) for v in line[1:9]]
        total, idle = sum(ticks), ticks[3] + ticks[4]
        previous, self._last = self._last, (total, idle)
        if previous is None or total == previous[0]:
            return 0
        busy = (total - previous[0]) - (idle - previous[1])
        return max(0, min(100, round(busy * 100 / (total - previous[0]))))


def memory(root=ROOT):
    fields = {}
    for line in (read_text(root / "proc/meminfo") or "").splitlines():
        key, _, rest = line.partition(":")
        fields[key] = int(rest.split()[0]) * 1024
    total, available = fields.get("MemTotal"), fields.get("MemAvailable")
    if not total or available is None:
        return None
    return {"total_bytes": total, "used_percent": round((total - available) * 100 / total)}


def storage(path="/"):
    stats = os.statvfs(path)
    total = stats.f_blocks * stats.f_frsize
    free = stats.f_bavail * stats.f_frsize
    used = (stats.f_blocks - stats.f_bfree) * stats.f_frsize
    return {
        "total_bytes": total,
        "free_bytes": free,
        "used_percent": round(used * 100 / (used + free)) if used + free else 0,
    }


def battery(root=ROOT):
    for supply in sorted((root / "sys/class/power_supply").glob("BAT*")):
        percent = read_int(supply / "capacity")
        if percent is not None:
            return {"percent": percent, "status": read_text(supply / "status") or "Unknown"}
    return None


def nvidia_suspended(root=ROOT):
    """True when the NVIDIA GPU sleeps. Reading this does not wake it."""
    for device in (root / "sys/bus/pci/devices").glob("*"):
        if read_text(device / "vendor") == "0x10de" and (read_text(device / "class") or "").startswith("0x03"):
            return read_text(device / "power/runtime_status") == "suspended"
    return False


def nvidia_name(root=ROOT):
    for info in (root / "proc/driver/nvidia/gpus").glob("*/information"):
        for line in (read_text(info) or "").splitlines():
            if line.startswith("Model:"):
                return line.split(":", 1)[1].strip()
    return None


class _Utilization(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]


class NvidiaGpu:
    """GPU clock, temperature and usage through NVML.

    Each query keeps the dGPU awake. After a few idle samples this class
    releases NVML for a while so the GPU is able to suspend.
    """

    IDLE_SAMPLES = 5
    BACKOFF_SECONDS = 20

    def __init__(self, root=ROOT, clock=time.monotonic):
        self._root = root
        self._clock = clock
        self._lib = None
        self._device = None
        self._idle = 0
        self._paused_until = 0.0

    def _open(self):
        if self._lib is not None:
            return True
        try:
            lib = ctypes.CDLL("libnvidia-ml.so.1")
        except OSError:
            return False
        device = ctypes.c_void_p()
        if lib.nvmlInit_v2() != 0:
            return False
        if lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(device)) != 0:
            lib.nvmlShutdown()
            return False
        self._lib, self._device = lib, device
        return True

    def _close(self):
        if self._lib is not None:
            self._lib.nvmlShutdown()
            self._lib = self._device = None

    def reading(self):
        asleep = {"asleep": True, "clock_mhz": 0, "usage": 0, "temp": None}
        if nvidia_suspended(self._root):
            self._close()
            return asleep
        if self._clock() < self._paused_until or not self._open():
            return asleep
        clock, temp, util = ctypes.c_uint(), ctypes.c_uint(), _Utilization()
        result = {"asleep": False, "clock_mhz": None, "usage": None, "temp": None}
        if self._lib.nvmlDeviceGetClockInfo(self._device, 0, ctypes.byref(clock)) == 0:
            result["clock_mhz"] = clock.value
        if self._lib.nvmlDeviceGetTemperature(self._device, 0, ctypes.byref(temp)) == 0:
            result["temp"] = temp.value
        if self._lib.nvmlDeviceGetUtilizationRates(self._device, ctypes.byref(util)) == 0:
            result["usage"] = util.gpu
        self._idle = self._idle + 1 if result["usage"] == 0 else 0
        if self._idle >= self.IDLE_SAMPLES:
            self._idle = 0
            self._paused_until = self._clock() + self.BACKOFF_SECONDS
            self._close()
        return result


def fan_rpm(root=ROOT):
    """Fan RPM from the EC tachometer registers, one value per fan.

    Needs root and `modprobe ec_sys`. The register layout is the usual Clevo
    one and is not verified on real hardware yet.
    """
    try:
        with open(root / "sys/kernel/debug/ec/ec0/io", "rb") as ec:
            ec.seek(0xD0)
            data = ec.read(4)
    except OSError:
        return []
    if len(data) != 4:
        return []
    result = []
    for offset in (0, 2):
        period = data[offset] << 8 | data[offset + 1]
        rpm = 2156220 // period if period else 0
        result.append(rpm if rpm <= 10000 else None)
    return result
