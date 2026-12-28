"""Qt side of the model. One worker thread does all reading and writing, so a
slow command never freezes the window."""

import logging
import queue
import threading

from PySide6.QtCore import Property, QObject, Signal, Slot

log = logging.getLogger("app")
_STOP = object()


def plain(value):
    """Turn what QML passes into what the helper accepts."""
    if hasattr(value, "toVariant"):
        value = value.toVariant()
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    # QML numbers arrive as floats, and the helper wants whole numbers.
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


class Backend(QObject):
    changed = Signal()
    failed = Signal(str)
    _polled = Signal(object)

    def __init__(self, model, interval=1.0):
        super().__init__()
        self._model = model
        self._interval = interval
        self._state = {}
        self._queue = queue.Queue()
        self._thread = threading.Thread(target=self._work, daemon=True)
        self._polled.connect(self._apply)

    @Property("QVariantMap", notify=changed)
    def state(self):
        return self._state

    @Slot(str, "QVariant")
    def act(self, name, value):
        self._queue.put((name, plain(value)))

    def start(self):
        self._thread.start()

    def stop(self):
        self._queue.put(_STOP)
        self._thread.join(timeout=5)

    def _apply(self, state):
        self._state = state
        self.changed.emit()

    def _work(self):
        item = None
        while item is not _STOP:
            if item:
                try:
                    self._model.act(*item)
                except Exception as error:  # shown to the user, never fatal
                    self.failed.emit(str(error))
            try:
                self._polled.emit(self._model.poll())
            except Exception:
                log.exception("could not read the system")
            try:
                item = self._queue.get(timeout=self._interval)
            except queue.Empty:
                item = None
