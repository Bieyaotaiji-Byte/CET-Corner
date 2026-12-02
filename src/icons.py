"""Small line icons drawn in logical coordinates with rounded caps and joins."""

from functools import lru_cache
from math import floor

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


def _path(*points, closed=False):
    path = QPainterPath(QPointF(*points[0]))
    for point in points[1:]:
        path.lineTo(*point)
    if closed:
        path.closeSubpath()
    return path


def _draw(painter, name, color):
    pen = QPen(color, 1.45, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if name == "refresh":
        arc = QPainterPath(QPointF(12.6, 6.0))
        arc.cubicTo(11.8, 3.8, 9.4, 2.4, 7.0, 3.0)
        arc.cubicTo(4.5, 3.4, 2.7, 5.7, 2.9, 8.3)
        arc.cubicTo(3.2, 13.9, 10.5, 14.9, 12.8, 10.1)
        painter.drawPath(arc)
        painter.drawPath(_path((12.7, 2.9), (12.7, 6.2), (9.4, 6.2)))
    elif name in ("eye", "eye_off"):
        eye = QPainterPath(QPointF(1.3, 8))
        eye.cubicTo(4.5, 2.1, 11.5, 2.1, 14.7, 8)
        eye.cubicTo(11.5, 13.9, 4.5, 13.9, 1.3, 8)
        painter.drawPath(eye)
        painter.drawEllipse(QPointF(8, 8), 1.9, 1.9)
        if name == "eye_off":
            painter.drawLine(QPointF(2, 2.3), QPointF(14, 13.7))
    elif name == "speaker":
        painter.drawPath(_path((2, 6), (4.6, 6), (8.1, 3), (8.1, 13),
                               (4.6, 10), (2, 10), closed=True))
        for x, height in ((10.2, 2.1), (12.3, 4.1)):
            wave = QPainterPath(QPointF(x, 8 - height))
            wave.quadTo(x + height, 8, x, 8 + height)
            painter.drawPath(wave)
    elif name == "stop":
        painter.setBrush(color)
        painter.drawRoundedRect(QRectF(3.7, 3.7, 8.6, 8.6), 1.4, 1.4)
    elif name == "copy":
        painter.drawRoundedRect(QRectF(5.9, 5.9, 7.3, 7.7), 1.3, 1.3)
        back = QPainterPath(QPointF(3.8, 10.2))
        back.quadTo(2.5, 10.2, 2.5, 8.9)
        back.lineTo(2.5, 3.8)
        back.quadTo(2.5, 2.5, 3.8, 2.5)
        back.lineTo(8.5, 2.5)
        back.quadTo(9.8, 2.5, 9.8, 3.8)
        painter.drawPath(back)
    elif name == "copy_all":
        painter.drawRoundedRect(QRectF(5.3, 2.1, 8.2, 9.7), 1.2, 1.2)
        painter.drawPath(_path((2.6, 5.2), (2.6, 13.1), (3.4, 13.9), (10.5, 13.9)))
        painter.drawLine(QPointF(7.7, 5.5), QPointF(11.2, 5.5))
        painter.drawLine(QPointF(7.7, 8.1), QPointF(10.1, 8.1))
    elif name in ("star", "star_filled"):
        if name == "star_filled":
            painter.setBrush(color)
        painter.drawPath(_path(
            (8, 1.9), (9.8, 5.7), (14, 6.3), (11, 9.3), (11.7, 13.5),
            (8, 11.5), (4.3, 13.5), (5, 9.3), (2, 6.3), (6.2, 5.7), closed=True,
        ))
    elif name == "check":
        painter.drawPath(_path((2.9, 8.0), (6.3, 11.3), (13.1, 4.4)))
    elif name in ("pin", "pin_filled"):
        painter.translate(8, 8)
        painter.rotate(32)
        if name == "pin_filled":
            painter.setBrush(color)
        painter.drawPath(_path(
            (-3.4, -5.7), (3.4, -5.7), (2.3, -4.1), (2.3, -1.2),
            (4.1, 1.2), (-4.1, 1.2), (-2.3, -1.2), (-2.3, -4.1), closed=True,
        ))
        painter.drawLine(QPointF(0, 1.4), QPointF(0, 6.2))
    else:
        raise ValueError(f"Unknown line icon: {name}")


@lru_cache(maxsize=128)
def line_icon(name: str, color: str, size: int = 16) -> QIcon:
    """Return a vector-drawn icon at common Windows screen scaling factors."""
    icon = QIcon()
    ink = QColor(color)
    for dpr in (1.0, 1.25, 1.5, 1.75, 2.0, 3.0, 4.0):
        pixels = floor(size * dpr + 0.5)  # Match Qt's rounding for half pixels.
        image = QPixmap(pixels, pixels)
        image.fill(Qt.GlobalColor.transparent)
        with QPainter(image) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(pixels / 16, pixels / 16)
            _draw(painter, name, ink)
        image.setDevicePixelRatio(dpr)
        icon.addPixmap(image)
    return icon
