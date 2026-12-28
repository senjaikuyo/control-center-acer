"""image://art/<colour or ->/<name>: the artwork, optionally repainted.

The original recolours white pictures by using them as a mask, so this does
the same: keep the transparency and replace the colour.
"""

from pathlib import Path

from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider


class ArtProvider(QQuickImageProvider):
    def __init__(self, folder):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._folder = Path(folder)

    def requestImage(self, identifier, size, requested):
        tint, _, name = identifier.partition("/")
        image = QImage(str(self._folder / name)).convertToFormat(
            QImage.Format.Format_ARGB32_Premultiplied)
        if tint != "-" and not image.isNull():
            painter = QPainter(image)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            painter.fillRect(image.rect(), QColor("#" + tint))
            painter.end()
        size.setWidth(image.width())
        size.setHeight(image.height())
        return image
