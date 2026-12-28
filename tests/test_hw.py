import json

from conftest import write
from hw import clevo, desktop, sensors


def test_request_numbers_follow_the_header():
    def request(direction, group, number):
        return direction << 30 | 8 << 16 | (0xEC + group) << 8 | number

    assert clevo.R_HWCHECK_CL == request(2, 0, 0x05)
    assert clevo.R_CL_FANINFO == tuple(request(2, 1, n) for n in (0x10, 0x11, 0x12))
    assert clevo.W_CL_FANSPEED == request(1, 2, 0x10)
    assert clevo.W_CL_PERF_PROFILE == request(1, 2, 0x15)


def test_cpu_readings(tmp_path):
    write(tmp_path, "proc/cpuinfo", "model name\t: 13th Gen Intel(R) Core(TM) i5-13420H\n")
    write(tmp_path, "sys/class/hwmon/hwmon3/name", "coretemp\n")
    write(tmp_path, "sys/class/hwmon/hwmon3/temp1_label", "Package id 0\n")
    write(tmp_path, "sys/class/hwmon/hwmon3/temp1_input", "53000\n")
    for cpu, khz in (("cpu0", "2000000"), ("cpu1", "2200000")):
        write(tmp_path, f"sys/devices/system/cpu/{cpu}/cpufreq/scaling_cur_freq", khz)
    assert sensors.cpu_name(tmp_path).endswith("i5-13420H")
    assert sensors.cpu_temp(tmp_path) == 53
    assert sensors.cpu_clock_mhz(tmp_path) == 2100


def test_cpu_usage_is_a_difference(tmp_path):
    usage = sensors.CpuUsage(tmp_path)
    write(tmp_path, "proc/stat", "cpu 100 0 100 800 0 0 0 0\n")
    assert usage.sample() == 0
    write(tmp_path, "proc/stat", "cpu 150 0 150 900 0 0 0 0\n")
    assert usage.sample() == 50


def test_memory(tmp_path):
    write(tmp_path, "proc/meminfo", "MemTotal: 1000 kB\nMemAvailable: 150 kB\n")
    assert sensors.memory(tmp_path) == {"total_bytes": 1024000, "used_percent": 85}


def test_sleeping_gpu_is_left_alone(tmp_path):
    device = "sys/bus/pci/devices/0000:01:00.0"
    write(tmp_path, f"{device}/vendor", "0x10de\n")
    write(tmp_path, f"{device}/class", "0x030000\n")
    write(tmp_path, f"{device}/power/runtime_status", "suspended\n")
    assert sensors.NvidiaGpu(tmp_path).reading()["asleep"] is True


def test_fan_rpm_from_ec(tmp_path):
    ec = write(tmp_path, "sys/kernel/debug/ec/ec0/io")
    data = bytearray(256)
    data[0xD0:0xD4] = (546).to_bytes(2, "big") + (1042).to_bytes(2, "big")
    ec.write_bytes(data)
    assert sensors.fan_rpm(tmp_path) == [3949, 2069]


def recorder(replies=()):
    calls = []

    def run(*args):
        calls.append(args)
        for needle, reply in replies:
            if needle in args:
                return reply
        return ""

    return calls, run


def test_night_light():
    calls, run = recorder()
    desktop.set_night_light(10, run=run)
    assert [c[-1] for c in calls] == ["Constant", "3500", "true"]
    calls.clear()
    desktop.set_night_light(0, run=run)
    assert len(calls) == 1 and calls[0][-1] == "false"


def test_touchpad_picks_only_touchpads():
    def run(*args):
        calls.append(args)
        if "devicesSysNames" in args:
            return json.dumps({"type": "as", "data": ["event3", "event5"]})
        if "touchpad" in args:
            return json.dumps({"type": "b", "data": args[5].endswith("event5")})
        return ""

    calls = []
    desktop.set_touchpad(False, run=run)
    writes = [c for c in calls if "set-property" in c]
    assert [c[4] for c in writes] == ["/org/kde/KWin/InputDevice/event5"]
    assert writes[0][-1] == "false"


def test_gnome_night_light(monkeypatch):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "ubuntu:GNOME")
    calls, run = recorder([("night-light-enabled", "true"), ("night-light-temperature", "uint32 3500")])
    desktop.set_night_light(10, run=run)
    assert {c[0] for c in calls} == {"gsettings"}
    assert [c[-1] for c in calls] == ["false", "0.0", "24.0", "3500", "true"]
    calls.clear()
    assert desktop.night_light(run=run) == 10


def test_gnome_touchpad(monkeypatch):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "GNOME")
    calls, run = recorder([("send-events", "'disabled'")])
    paths = desktop.touchpads(run=run)
    assert desktop.touchpad_enabled(run=run, paths=paths) is False
    calls.clear()
    desktop.set_touchpad(True, run=run, paths=paths)
    assert [c[1] for c in calls] == ["set"] and calls[0][-1] == "enabled"


def test_plasma_5_tools(monkeypatch):
    monkeypatch.setattr(desktop.shutil, "which", lambda name: name if name.endswith("5") else None)
    calls, run = recorder()
    desktop.set_night_light(0, run=run)
    assert calls[0][0] == "kwriteconfig5" and "--notify" not in calls[0]
    assert calls[-1][:3] == ("busctl", "--user", "emit")


def test_airplane_and_volume():
    radios = {"rfkilldevices": [{"soft": "blocked"}, {"soft": "blocked"}]}
    _, run = recorder([("--json", json.dumps(radios)), ("get-volume", "Volume: 0.45 [MUTED]")])
    assert desktop.airplane_enabled(run=run) is True
    assert desktop.volume(run=run) == 45
