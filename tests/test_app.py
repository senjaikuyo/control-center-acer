import functools
import json
import os
import struct
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

import pytest

from app import assets, resources
from app.model import Model
from conftest import write
from helper.daemon import Helper, serve
from hw import client, clevo

SRC = Path(__file__).resolve().parent.parent / "src"
SCRIPT = SRC.parent / "scripts/extract_assets.py"


def seven_bit(number):
    out = bytearray()
    while number >= 0x80:
        out.append(number & 0x7F | 0x80)
        number >>= 7
    out.append(number)
    return bytes(out)


def table(entries, type_code=0x21):
    """A .resources table laid out the way .NET writes it."""
    reader = b"System.Resources.ResourceReader"
    head = seven_bit(len(reader)) + reader
    out = bytearray(resources.MAGIC + struct.pack("<ii", 1, len(head)) + head)
    out += struct.pack("<iii", 2, len(entries), 0)
    out += b"PADPADP"[:-len(out) % 8]
    names, data, positions = bytearray(), bytearray(), []
    for name, content in entries.items():
        positions.append(len(names))
        encoded = name.encode("utf-16-le")
        names += seven_bit(len(encoded)) + encoded + struct.pack("<i", len(data))
        data += seven_bit(type_code) + struct.pack("<i", len(content)) + content
    out += bytes(4 * len(entries))  # hashes, which the reader does not need
    out += struct.pack(f"<{len(positions)}i", *positions)
    section = len(out) + 4 + len(names)
    out += struct.pack("<i", section) + names + data
    return bytes(out)


def test_reads_tables_inside_a_program():
    files = {"image/a.png": b"first", "image/b%20c.png": b"x" * 300}
    program = b"MZ junk " + resources.MAGIC + b"\0" * 7 + table(files) + b"tail"
    assert resources.read(program) == {"image/a.png": b"first", "image/b c.png": b"x" * 300}


def test_truncated_table_is_ignored():
    assert resources.read(table({"image/a.png": b"first"})[:-3]) == {}


@pytest.mark.parametrize("kind", ["zip", "folder"])
def test_extractor_writes_only_wanted_pictures(tmp_path, kind):
    program = table({"image/main/btn_close.png": b"close", "image/other.png": b"no",
                     "../../escape.png": b"no"})
    if kind == "zip":
        source = tmp_path / "cc.zip"
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr("FnKey\\CC40\\CC40.exe", program)
    else:
        source = tmp_path / "cc"
        (source / "CC40").mkdir(parents=True)
        (source / "CC40/CC40.exe").write_bytes(program)
    target = tmp_path / "out"
    result = subprocess.run([sys.executable, SCRIPT, source], capture_output=True, text=True,
                            env={**os.environ, "ACC_ASSETS": str(target)})
    assert result.returncode == 1  # the other pictures are still missing
    assert f"1 of {len(assets.FILES)} pictures" in result.stdout
    assert [p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()] == [
        "cc40/image/main/btn_close.png"]
    assert not (tmp_path / "escape.png").exists()


STATUS = {
    "fans": [{"percent": 58, "temp": 53, "rpm": 3949}, {"percent": 28, "temp": 43}],
    "thermal_override": False,
    "camera": True,
    "fn_lock": None,
    "battery": {"type": "Standard", "start": 40, "end": 100},
    "keyboard": {"zones": 1, "color": [255, 0, 0], "level": 2, "hardware_modes": []},
    "settings": {"power_mode": "quiet", "fan_mode": "max", "fan_speeds": None, "charge": {},
                 "win_lock": True, "keyboard": {"effect": "breathe"},
                 "sleep_timer": {"enabled": True, "seconds": 90}},
}


class Gpu:
    def reading(self):
        return {"asleep": False, "clock_mhz": 210, "usage": 0, "temp": 43}


class Session:
    """Stands in for the desktop commands and remembers what was run."""

    def __init__(self):
        self.commands = []

    def __call__(self, *args):
        self.commands.append(args)
        if args[0] == "wpctl" and args[1] == "get-volume":
            return "Volume: 0.40\n"
        raise OSError("not available")


@pytest.fixture
def parts(root):
    calls, session, now = [], Session(), [0.0]

    def call(cmd, **params):
        calls.append((cmd, params))
        return STATUS

    model = Model(root=root, call=call, run=session, gpu=Gpu(), clock=lambda: now[0],
                  storage=lambda path: {"total_bytes": 261 * 1024 ** 3, "used_percent": 77})
    return model, calls, session, now


def test_poll_combines_helper_sensors_and_session(parts):
    state = parts[0].poll()
    assert state["helper"] is True
    assert (state["fanCount"], state["fanRpm"]) == (2, [3949, None])
    assert (state["powerMode"], state["fanMode"]) == ("quiet", "max")
    assert (state["winLock"], state["camera"], state["fnLock"]) == (True, True, None)
    assert (state["kbZones"], state["kbEffect"], state["kbHardware"]) == (1, "breathe", False)
    assert state["chargeMode"] == "maximum"
    assert (state["sleepEnabled"], state["sleepSeconds"]) == (True, 90)
    assert (state["gpuClock"], state["diskGB"], state["batteryPercent"]) == (210, 261, 72)
    assert state["volume"] == 40
    assert state["touchpad"] is None and state["airplane"] is None and state["night"] is None
    json.dumps(state)  # everything has to fit into a QML object


def test_poll_without_helper_still_reads_the_system(root):
    def call(cmd, **params):
        raise client.HelperError("no socket")

    model = Model(root=root, call=call, run=Session(), gpu=Gpu(), storage=lambda path: None)
    state = model.poll()
    assert (state["helper"], state["helperError"]) == (False, "no socket")
    assert state["batteryPercent"] == 72 and state["diskGB"] is None


def test_touchpad_search_is_not_repeated_every_second(parts):
    model, _, session, now = parts
    model.poll()
    searches = len([c for c in session.commands if c[0] == "busctl"])
    model.poll()
    assert len([c for c in session.commands if c[0] == "busctl"]) == searches
    now[0] = 31.0
    model.poll()
    assert len([c for c in session.commands if c[0] == "busctl"]) > searches


@pytest.mark.parametrize("action,value,sent", [
    ("fan", {"mode": "custom", "speeds": [40, 50]}, ("set_fan", {"mode": "custom", "speeds": [40, 50]})),
    ("charge", {"mode": "maximum"}, ("set_charge", {"mode": "maximum"})),
    ("camera", False, ("set_camera", {"enabled": False})),
    ("fnLock", True, ("set_fn_lock", {"enabled": True})),
    ("winLock", True, ("set_win_lock", {"enabled": True})),
    ("keyboard", {"level": 3}, ("set_keyboard", {"level": 3})),
    ("sleep", {"enabled": True, "seconds": 30}, ("set_sleep_timer", {"enabled": True, "seconds": 30})),
    ("power", "quiet", ("set_power_mode", {"mode": "quiet"})),
])
def test_actions_reach_the_helper(parts, action, value, sent):
    model, calls, _, _ = parts
    try:
        model.act(action, value)
    except OSError:
        pass  # the fake session has no power profile service
    assert calls[0] == sent


def test_unknown_action_is_refused(parts):
    with pytest.raises(ValueError):
        parts[0].act("reboot", True)


def test_window_model_against_the_real_helper(tmp_path, root, ec, kbd):
    """The keys the model reads and the requests it sends match the helper."""
    device = clevo.ClevoDevice(write(tmp_path, "tuxedo_io"), ioctl=ec)
    helper = Helper(device, root=root, state_path=tmp_path / "state.json", ioctl=kbd)
    socket_path = tmp_path / "helper.sock"
    stop = threading.Event()
    server = threading.Thread(target=serve, args=(helper, socket_path, None, stop.is_set))
    server.start()
    try:
        for _ in range(200):
            if socket_path.exists():
                break
            time.sleep(0.01)
        model = Model(root=root, call=functools.partial(client.call, path=socket_path),
                      run=Session(), gpu=Gpu(), storage=lambda path: None)
        state = model.poll()
        assert state["helper"] is True
        assert (state["fanCount"], state["kbZones"], state["camera"]) == (2, 1, True)
        assert state["chargeSupported"] is True and state["winLock"] is False

        model.act("fan", {"mode": "custom", "speeds": [60, 70]})
        model.act("camera", False)
        model.act("fnLock", True)
        model.act("winLock", True)
        model.act("charge", {"mode": "custom", "start": 50, "end": 90})
        model.act("keyboard", {"color": [0, 255, 0], "level": 2, "effect": "custom"})
        model.act("sleep", {"enabled": True, "seconds": 90})
        state = model.poll()
    finally:
        stop.set()
        server.join(timeout=5)
    assert state["fanMode"] == "custom" and state["fanSpeeds"] == [60, 70]
    assert (state["camera"], state["fnLock"], state["winLock"]) == (False, True, True)
    assert (state["chargeMode"], state["chargeStart"], state["chargeEnd"]) == ("custom", 50, 90)
    assert (state["kbColor"], state["kbLevel"]) == ([0, 255, 0], 2)
    assert (state["sleepEnabled"], state["sleepSeconds"]) == (True, 90)


SMOKE = """
import sys
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QTimer, qInstallMessageHandler
messages = []
qInstallMessageHandler(lambda kind, context, text: messages.append(text))
import main
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication
from app import assets

class Fake:
    def poll(self):
        return {"helper": True, "kbZones": 3, "kbHardware": True, "kbColor": [0, 255, 0],
                "kbLevel": 4, "fanCount": 2, "chargeSupported": True, "chargeMode": "custom",
                "chargeStart": 70, "chargeEnd": 80, "fanMode": "custom"}
    def act(self, name, value):
        pass

app = QApplication([])
picture = QImage(8, 8, QImage.Format.Format_ARGB32)
picture.fill(QColor("white"))
for name in assets.FILES:
    path = assets.default_dir() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    picture.save(str(path))
engine, backend = main.create(app, Fake())
backend.start()
window = engine.rootObjects()[0]
for step, page in enumerate((0, 1, 2)):
    QTimer.singleShot(200 + 200 * step, lambda page=page: window.setProperty("page", page))
QTimer.singleShot(1000, app.quit)
app.exec()
assert backend.state["helper"]
del engine
backend.stop()
for message in messages:
    if ".qml" in message:
        print(message)
"""


def test_window_loads_without_qml_warnings(tmp_path):
    pytest.importorskip("PySide6.QtQuick")
    env = {**os.environ, "ACC_ASSETS": str(tmp_path), "QT_QPA_PLATFORM": "offscreen",
           "QT_QUICK_BACKEND": "software"}
    result = subprocess.run([sys.executable, "-c", SMOKE, str(SRC)], capture_output=True,
                            text=True, env=env, timeout=60)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""



def test_the_repository_ships_every_picture():
    assert assets.missing(SRC.parent / "artwork") == []
