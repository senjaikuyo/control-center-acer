#!/usr/bin/env python3
"""Control Center for Clevo based Acer laptops on Linux."""

import signal
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))

from PySide6.QtCore import QUrl  # noqa: E402
from PySide6.QtGui import QFontDatabase  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from app import assets  # noqa: E402
from app.backend import Backend  # noqa: E402
from app.images import ArtProvider  # noqa: E402
from app.model import Model  # noqa: E402

# The original uses Segoe UI. The stand-ins are wider, so they are drawn smaller.
FONTS = (("Segoe UI", 1.0), ("Selawik", 1.0), ("Open Sans", 0.96), ("Noto Sans", 0.96))


def pick_font():
    installed = set(QFontDatabase.families())
    for family, scale in FONTS:
        if family in installed:
            return family, scale
    return QApplication.font().family(), 0.96


def create(app, model):
    """Load the window. Returns (engine, backend), or None if the QML failed."""
    folder = assets.default_dir()
    backend = Backend(model)
    engine = QQmlApplicationEngine()
    engine.addImageProvider("art", ArtProvider(folder))
    family, scale = pick_font()
    context = engine.rootContext()
    context.setContextProperty("backend", backend)
    context.setContextProperty("uiFont", family)
    context.setContextProperty("fontScale", scale)
    engine.load(QUrl.fromLocalFile(str(SRC / "app/qml/Main.qml")))
    return (engine, backend) if engine.rootObjects() else None


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    app = QApplication(sys.argv)
    app.setApplicationName("acer-control-center")
    app.setDesktopFileName("com.acer.ControlCenterLinux")
    folder = assets.default_dir()
    if assets.missing(folder):
        message = (f"Artwork not found in {folder}\n\nRun: python3 "
                   f"{SRC.parent}/scripts/extract_assets.py /path/to/cc-utama.zip")
        print(message, file=sys.stderr)
        QMessageBox.critical(None, "Control Center", message)
        return 1
    loaded = create(app, Model())
    if loaded is None:
        return 1
    engine, backend = loaded
    backend.start()
    code = app.exec()
    del engine  # before the backend it refers to
    backend.stop()
    return code


if __name__ == "__main__":
    sys.exit(main())
