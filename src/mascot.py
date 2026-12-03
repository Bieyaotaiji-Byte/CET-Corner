"""Image-backed study companion and its transient comic speech bubble."""

from dataclasses import dataclass
from itertools import count
from math import exp, sin, tau
import os
from pathlib import Path
import random
import re
import shutil
from tempfile import NamedTemporaryFile
from time import monotonic

from PySide6.QtCore import QByteArray, QBuffer, QEvent, QFile, QIODevice, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QImageReader, QLinearGradient, QMovie,
    QPainter, QPainterPath, QPen, QPixmap,
)
from PySide6.QtWidgets import QWidget

from . import paths
from .config import BUILTIN_MASCOTS
from .themes import THEMES


_STATE_NAME = re.compile(r"^(?:(.+?)[._ -])?(idle|hover|happy)$", re.I)
_PREFERRED_FAMILY = "page"
_SIZE = 96
_SPEECH = {
    "click": ("我趴稳啦，轮到你读这句！", "偷看我？先把这句读完嘛。", "给这句换个主语试试？"),
    "favorite": ("收进书签，考前一起翻！", "这句归你啦，记得来复习。"),
    "mastered": ("这句毕业啦，击个掌！", "好耶，又多会一种写法！"),
    "drop": ("新同桌报到，开始陪读！",),
    "template": ("先记骨架，再试着填空！",),
    "example": ("换了话题，骨架还认得吗？",),
    "reveal": ("和你默念的一样吗？再读一遍！",),
    "goal": ("今天五句集齐啦，击个掌！",),
}
_PAGE_BONUS_SPEECH = (
    "陪读彩蛋在此，先把这句拿下！",
    "小小陪读彩蛋来查岗啦。",
    "陪读彩蛋守着窗台，别偷懒！",
)

_POSITION_SPEECH = {
    "opening": {"template": "开头先看骨架，话题往哪儿填？", "example": "看看这句怎样带出话题！",
                "mastered": "开头会写啦！换个话题再试试。"},
    "body": {"template": "抓住连接处，论证就有路可走！", "example": "这回换个话题，理由还接得上吗？",
             "mastered": "这句学会啦，下一段用它展开！"},
    "ending": {"template": "收尾先抓骨架，再扣回题目！", "example": "注意最后几个词，观点收住啦！",
               "mastered": "漂亮收尾！这招记进你的句库啦。"},
}


def _study_line(reason, sentence, topic):
    if reason == "page_bonus":
        return random.choice(_PAGE_BONUS_SPEECH)
    inversion = "倒装" in getattr(sentence, "pattern_name", "")
    if reason == "example" and topic and len(topic) <= 10:
        return f"换成「{topic}」，倒装还在！" if inversion else f"同一副骨架，这次写「{topic}」！"
    if inversion and reason == "template":
        return "先找真正的主语，倒装就顺啦！"
    if inversion and reason == "mastered":
        return "倒装会用啦，换题也能写！"
    contextual = _POSITION_SPEECH.get(getattr(sentence, "position", ""), {})
    return contextual.get(reason) or random.choice(_SPEECH.get(reason, _SPEECH["click"]))


@dataclass
class _Sprite:
    still: QPixmap
    gif: QByteArray | None = None


def _decode(path, suffix=None):
    expected = (suffix or path.suffix).lower().lstrip(".")
    source = QFile(str(path))
    if not source.open(QIODevice.OpenModeFlag.ReadOnly):
        return None
    reader = QImageReader(source)
    reader.setDecideFormatFromContent(True)
    if bytes(reader.format()).lower() != expected.encode("ascii") or not reader.canRead():
        return None
    size = reader.size()
    if size.isValid() and max(size.width(), size.height()) > 672:
        reader.setScaledSize(size.scaled(672, 672, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    if image.isNull():
        return None
    # A filename-backed QMovie keeps a Windows sharing lock. Keep the compressed
    # stream so users can replace the active artwork and reload it from the tray.
    gif = source.readAll() if expected == "gif" and source.seek(0) else None
    return _Sprite(QPixmap.fromImage(image), gif)


def _identity(path):
    match = _STATE_NAME.fullmatch(path.stem.casefold())
    if match:
        return (match[1] or "", match[2])
    return (None, "idle")


def _load_family(folder, selected, required_family=None):
    try:
        files = sorted(
            (p for p in folder.iterdir() if paths.is_mascot_filename(p.name) and p.is_file()),
            key=lambda p: (p.name.casefold(), p.name),
        )
    except OSError:
        return {}, None
    # A selected file wins. For automatic discovery prefer a named idle pose,
    # then the bundled Companion A variant over the stock illustration.
    def priority(path):
        family, state = _identity(path)
        return (path != selected_path, state != "idle", family != _PREFERRED_FAMILY,
                family is None)

    selected_path = folder / selected if selected else None
    for base in sorted(files, key=priority):
        family, base_state = _identity(base)
        if required_family is not None and family != required_family:
            continue
        sprite = _decode(base)
        if sprite is None:
            continue
        poses = {base_state: sprite}
        if family is not None:
            for other in files:
                other_family, state = _identity(other)
                if other_family == family and state not in poses:
                    if pose := _decode(other):
                        poses[state] = pose
        poses.setdefault("idle", sprite)
        return poses, family
    return {}, None


def _same_content(first, second):
    if first.stat().st_size != second.stat().st_size:
        return False
    with first.open("rb") as left, second.open("rb") as right:
        while block := left.read(128 * 1024):
            if block != right.read(len(block)):
                return False
        return not right.read(1)


def _import_file(source, folder):
    """Validate the staged copy, then publish a complete file without replacement."""
    if not paths.is_mascot_filename(source.name) or not source.is_file():
        raise ValueError("请选择本地的 PNG、GIF 或 WebP 图片。")
    if not source.is_symlink() and source.parent.resolve() == folder.resolve():
        if _decode(source) is None:
            raise ValueError("图片无法解码，或扩展名与格式不符。")
        return source.name

    folder.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with NamedTemporaryFile(dir=folder, prefix=".mascot-", suffix=".tmp", delete=False) as output:
            staged = Path(output.name)
            with source.open("rb") as input_file:
                shutil.copyfileobj(input_file, output)
        if _decode(staged, source.suffix) is None:
            raise ValueError("图片无法解码，或扩展名与格式不符。")
        for index in count(1):
            name = source.name if index == 1 else f"{source.stem} ({index}){source.suffix}"
            target = folder / name
            try:
                if os.name == "nt":
                    os.rename(staged, target)  # Windows raises FileExistsError on collision.
                else:
                    os.link(staged, target)
                return name
            except FileExistsError:
                if not target.is_symlink() and target.is_file() and _same_content(staged, target):
                    return name
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


class _Bubble(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("mascotBubble")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.theme = next(iter(THEMES.values()))
        self.message = ""
        self.alpha = 1.0
        self.ink_font = QFont()
        self.ink_font.setFamilies(["Microsoft YaHei UI", "Segoe UI", "sans-serif"])
        self.ink_font.setPixelSize(12)
        self.ink_font.setWeight(QFont.Weight.DemiBold)
        self.hide()

    def place(self, mascot):
        bounds = self.parentWidget().rect()
        desired = QFontMetrics(self.ink_font).horizontalAdvance(self.message) + 30
        right = min(bounds.width() - 2, mascot.x() + 8)
        width = max(1, min(desired, right - 2))
        self.setGeometry(max(2, right - width), max(1, min(bounds.height() - 31, mascot.y() + 17)), width, 30)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(self.alpha)
        shape = QPainterPath()
        shape.addRoundedRect(QRectF(1, 1, self.width() - 11, 26), 10, 10)
        tail = QPainterPath(QPointF(self.width() - 13, 14))
        tail.lineTo(self.width() - 1, 24)
        tail.lineTo(self.width() - 15, 22)
        tail.closeSubpath()
        p.setPen(QPen(QColor(self.theme.border), 1.3))
        p.setBrush(QColor(self.theme.menu))
        p.drawPath(shape.united(tail))
        p.setFont(self.ink_font)
        p.setPen(QColor(self.theme.text))
        box = self.rect().adjusted(7, 0, -15, -2)
        label = QFontMetrics(self.ink_font).elidedText(self.message, Qt.TextElideMode.ElideRight, box.width())
        p.drawText(box, Qt.AlignmentFlag.AlignCenter, label)
        p.end()


def _paint_spirit(p, target, phase, happy):
    """Small cat-eared starlight slime used when no image can be decoded."""
    p.save()
    p.translate(target.topLeft())
    p.scale(target.width() / 84, target.height() / 84)
    body = QPainterPath(QPointF(14, 52))
    body.cubicTo(15, 44, 20, 39, 22, 36)
    body.cubicTo(21, 30, 19, 18, 23, 17)
    body.cubicTo(26, 16, 32, 22, 36, 26)
    body.quadTo(42, 23, 49, 26)
    body.cubicTo(54, 23, 61, 15, 64, 18)
    body.quadTo(66, 21, 62, 36)
    body.cubicTo(68, 42, 72, 49, 72, 56)
    body.cubicTo(71, 68, 58, 70, 44, 69)
    body.cubicTo(28, 71, 11, 67, 14, 52)
    body.closeSubpath()
    fill = QLinearGradient(30, 21, 54, 72)
    fill.setColorAt(0, QColor("#FFF8DE"))
    fill.setColorAt(0.58, QColor("#F7DDEA"))
    fill.setColorAt(1, QColor("#CDB9F0"))
    p.setPen(QPen(QColor("#584566"), 1.8))
    p.setBrush(fill)
    p.drawPath(body)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#ECADBD"))
    for x in (25, 54):
        p.drawEllipse(QRectF(x, 53, 6, 2.8))
    p.setBrush(QColor("#5B455E"))
    eye = 1.1 if phase % 4.3 < 0.16 or happy else 4.0
    for x in (33, 49):
        p.drawRoundedRect(QRectF(x, 50-eye/2, 3.2, eye), 1.5, 1.5)
    star = QPainterPath(QPointF(43, 30))
    for x, y in ((44.5, 34), (48, 35), (44.5, 36.5), (43, 40), (41.5, 36.5), (38, 35), (41.5, 34)):
        star.lineTo(x, y)
    star.closeSubpath()
    p.setBrush(QColor("#F3B758"))
    p.drawPath(star)
    p.restore()


class MascotWidget(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        # The transparent gutter contains a rotated 96-DIP square at peak hop.
        self.resize(104, 118)
        self.setObjectName("mascot")
        self.setAccessibleName("学习伙伴")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self._bubble = _Bubble(parent)
        self.destroyed.connect(self._bubble.deleteLater)
        parent.installEventFilter(self)
        self._poses = {}
        self._family = None
        self._sprite = None
        self._movie = None
        self._hovered = False
        self._speaking = False
        self._pointer_inside = False
        self._selected = None
        self._started = monotonic()
        self._hop_since = None
        self._feedback_pose = "happy"
        self._bubble_since = None
        self._suppress_double_release = False
        self._timer = QTimer(self, interval=33)
        self._timer.timeout.connect(self._tick)
        self.reload(None)

    def configure(self, theme, selected=None):
        self._bubble.theme = theme
        self._bubble.update()
        if self._selected != selected:
            self.reload(selected)

    def reload(self, selected=None):
        self._selected = selected if (paths.is_mascot_filename(selected) or
                                      isinstance(selected, str) and selected in BUILTIN_MASCOTS) else None
        if self._selected in BUILTIN_MASCOTS:
            self._poses, self._family = _load_family(
                paths.bundled_mascots_dir(), None, BUILTIN_MASCOTS[self._selected])
        else:
            self._poses, self._family = _load_family(paths.user_mascots_dir(), self._selected)
            if not self._poses:
                self._poses, self._family = _load_family(paths.bundled_mascots_dir(), self._selected)
        self._show_pose()

    def install_file(self, path: Path) -> str:
        try:
            name = _import_file(Path(path), paths.user_mascots_dir())
        except (OSError, RuntimeError) as exc:
            raise ValueError("无法保存桌宠图片，请检查文件和目录权限。") from exc
        self.reload(name)
        self.celebrate("drop")
        return name

    def set_hovered(self, hovered):
        self._hovered = hovered
        self._show_pose()

    def set_speaking(self, speaking):
        self._speaking = bool(speaking)
        self._show_pose()

    def celebrate(self, reason="click", sentence=None, *, topic=None):
        if self.isVisible():
            self._hop_since = monotonic()
            teaching = reason in ("example", "template") and "hover" in self._poses
            self._feedback_pose = "hover" if teaching else "happy"
            self.notify(_study_line(reason, sentence, topic))
            self._show_pose()

    def notify(self, message):
        if not self.isVisible():
            return
        self._bubble_since = monotonic()
        self._bubble.message = message
        self._bubble.alpha = 1.0
        self._bubble.place(self)
        self._bubble.show()
        self._bubble.raise_()
        self._bubble.update()

    def dismiss(self):
        self._bubble_since = self._hop_since = None
        self._bubble.hide()
        self._show_pose()

    def _show_pose(self):
        state = "idle"
        if self._hop_since is not None:
            state = self._feedback_pose
        elif self._speaking or self._hovered or self._pointer_inside:
            state = "hover"
        sprite = self._poses.get(state, self._poses.get("idle"))
        if sprite is not self._sprite:
            if self._movie is not None:
                self._movie.stop()
                self._movie.deleteLater()
                self._movie = None
            self._sprite = sprite
            if sprite and sprite.gif is not None:
                self._movie = QMovie(self)
                buffer = QBuffer(self._movie)
                buffer.setData(sprite.gif)
                buffer.open(QIODevice.OpenModeFlag.ReadOnly)
                self._movie.setDevice(buffer)
                self._movie.setScaledSize(sprite.still.size())
                self._movie.frameChanged.connect(lambda _frame: self.update())
                if self.isVisible():
                    self._movie.start()
        self.update()

    def _tick(self):
        now = monotonic()
        if self._hop_since is not None and now - self._hop_since >= 0.85:
            self._hop_since = None
            self._show_pose()
        if self._bubble_since is not None:
            remaining = 2.5 - (now - self._bubble_since)
            if remaining <= 0:
                self._bubble_since = None
                self._bubble.hide()
            elif remaining < 0.32:
                self._bubble.alpha = remaining / 0.32
                self._bubble.update()
        self.update()

    def paintEvent(self, event):
        now = monotonic()
        phase = now - self._started
        offset = (1.3 * sin(tau * phase / 3.2) if self._speaking
                  else 2.5 * sin(tau * phase / 2.8))
        if self._hop_since is not None:
            t = now - self._hop_since
            offset -= 7.0 * exp(-4.8 * t) * abs(sin(12 * t))
        size = min(_SIZE, self.width(), self.height())
        box = QRectF((self.width() - size) / 2, (self.height() - size) / 2 + offset, size, size)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        center = box.center()
        p.translate(center)
        p.rotate((.8 if self._speaking else 1.45) * sin(tau * phase / 4.6))
        p.translate(-center)
        if self._sprite:
            frame = self._movie.currentPixmap() if self._movie else QPixmap()
            if frame.isNull():
                frame = self._sprite.still
            scale = size / max(frame.width(), frame.height())
            rect = QRectF(0, 0, frame.width() * scale, frame.height() * scale)
            rect.moveCenter(box.center())
            p.drawPixmap(rect, frame, QRectF(frame.rect()))
        else:
            _paint_spirit(p, box, phase, self._hop_since is not None)
        p.end()

    def showEvent(self, event):
        super().showEvent(event)
        self._started = monotonic()
        self._timer.start()
        if self._movie:
            self._movie.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._timer.stop()
        self._pointer_inside = False
        self.dismiss()
        if self._movie:
            self._movie.setPaused(True)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._suppress_double_release:
            self._suppress_double_release = False
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.celebrate("click")
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self._suppress_double_release = True
            self.celebrate("page_bonus" if self._family == "page" else "click")
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._suppress_double_release = False
            event.accept()
        else:
            super().mousePressEvent(event)

    def enterEvent(self, event):
        super().enterEvent(event)
        self._pointer_inside = True
        self._show_pose()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._pointer_inside = False
        self._show_pose()

    def moveEvent(self, event):
        super().moveEvent(event)
        self._bubble.place(self)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._bubble.place(self)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Resize and watched is self.parentWidget():
            self._bubble.place(self)
        return super().eventFilter(watched, event)
