"""Compact, keyboard-operable study selectors and the three-part essay indicator."""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QToolButton, QWidget
from .config import DAILY_GOAL


class PositionStrip(QWidget):
    labels = (("opening", "开"), ("body", "论"), ("ending", "结"))

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.position = None
        self.theme = None

    def configure(self, position, theme):
        self.position, self.theme = position, theme
        name = {"opening": "开头段", "body": "主体论证段", "ending": "结尾段"}.get(position, "")
        self.setAccessibleName(name)
        self.setToolTip(name)
        self.update()

    def paintEvent(self, event):
        if not self.theme or not self.position:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = (self.width() - 4) / 3
        f = self.font()
        f.setPixelSize(10)
        f.setBold(True)
        p.setFont(f)
        for i, (key, label) in enumerate(self.labels):
            active = self.position == key
            rect = QRectF(i * (w + 2) + .5, 1.5, w - 1, self.height() - 3)
            p.setPen(QPen(QColor(self.theme.accent if active else self.theme.rule), .8))
            p.setBrush(QColor(self.theme.tint if active else self.theme.surface))
            p.drawRoundedRect(rect, 5, 5)
            p.setPen(QColor(self.theme.accent if active else self.theme.muted))
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)
        p.end()


class StudyBar(QWidget):
    mode_selected = Signal(str)
    example_selected = Signal(int)
    reveal_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.mode_buttons = {}
        for key, label in (("template", "万能骨架"), ("example", "真题套用")):
            button = self._button(label, "mode")
            button.clicked.connect(lambda checked=False, m=key: self.mode_selected.emit(m))
            self.mode_buttons[key] = button
        self.example_buttons = []
        self.reveal_button = self._button("揭晓", "reveal")
        self.reveal_button.setCheckable(False)
        self.reveal_button.clicked.connect(self.reveal_requested.emit)
        self._topics = ()
        self._theme = None
        self._progress_text = ""
        self._count = 0
        self._segment_rect = self._progress_rect = QRectF()

    def _button(self, text, name):
        b = QToolButton(self)
        b.setObjectName(name)
        b.setText(text)
        b.setAccessibleName(text)
        b.setToolTip(text)
        b.setCheckable(True)
        b.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def configure(self, sentence, mode, selected, recall, revealed, theme, size):
        self._theme = theme
        self.setStyleSheet(f"""
            QToolButton {{ background: transparent; color: {theme.muted}; border: 1px solid transparent;
                border-radius: 9px; font-size: {size}px; padding: 0; }}
            QToolButton#mode:checked {{ background: {theme.surface}; border-color: {theme.rule};
                color: {theme.accent}; font-weight: 700; }}
            QToolButton#topic, QToolButton#reveal {{ border-color: {theme.rule}; background: {theme.surface}; }}
            QToolButton#topic:checked, QToolButton#reveal {{ color: {theme.accent};
                border-color: {theme.accent}; background: {theme.tint}; }}
            QToolButton:hover, QToolButton:focus {{ border-color: {theme.accent}; }}
        """)
        topics = tuple(example.topic for example in sentence.examples) if sentence else ()
        if topics != self._topics:
            for b in self.example_buttons:
                b.hide()
                b.deleteLater()
            self.example_buttons.clear()
            self._topics = topics
            for i, topic in enumerate(topics):
                b = self._button(topic, "topic")
                b.clicked.connect(lambda checked=False, index=i: self.example_selected.emit(index))
                self.example_buttons.append(b)
        for name, b in self.mode_buttons.items():
            b.setChecked(mode == name)
            action = "当前显示" if mode == name else "切换到"
            b.setToolTip(action + b.accessibleName())
        for i, b in enumerate(self.example_buttons):
            b.setVisible(mode == "example")
            b.setChecked(i == selected)
            b.setToolTip(("当前范例：" if i == selected else "查看范例：") + b.accessibleName())
        label = "已揭晓" if revealed else "揭晓"
        self.reveal_button.setToolTip("当前短语已揭晓" if revealed else "显示被遮住的加分短语")
        self.reveal_button.setAccessibleName(label)
        self.reveal_button.setVisible(recall)
        self.reveal_button.setEnabled(not revealed)

    def set_progress(self, streak, count):
        self._count = min(DAILY_GOAL, count)
        self._progress_text = f"连续 {streak} 天 · 今日 {self._count}/{DAILY_GOAL}"
        self.setAccessibleName(self._progress_text)
        self.setToolTip(f"今天已练习 {count} 个不同句式，每日目标 {DAILY_GOAL} 个")
        self.update()

    def fit_width(self, width):
        buttons = list(self.mode_buttons.values())
        natural = [b.fontMetrics().horizontalAdvance(b.accessibleName()) + 19 for b in buttons]
        seg_width = min(width, sum(natural) + 4)
        self._segment_rect = QRectF(.5, .5, max(1, seg_width - 1), 26)
        x = 2
        for b, amount in zip(buttons, natural):
            w = max(1, (seg_width - 4) * amount // sum(natural))
            b.setGeometry(x, 2, w, 23)
            b.setText(b.fontMetrics().elidedText(b.accessibleName(), Qt.TextElideMode.ElideRight, w - 2))
            x += w
        progress_width = min(width, max(105, self.fontMetrics().horizontalAdvance(self._progress_text) + 3))
        if width >= seg_width + 8 + progress_width:
            self._progress_rect = QRectF(width - progress_width, 0, progress_width, 25)
            y = 31
        else:
            self._progress_rect = QRectF(1, 29, progress_width, 25)
            y = 57
        x = 0
        row_height = 0
        for b in [self.reveal_button, *self.example_buttons]:
            if b.isHidden():
                continue
            caption = "已揭晓" if b is self.reveal_button else b.accessibleName()
            w = min(width, b.fontMetrics().horizontalAdvance(caption) + 18)
            if x and x + w > width:
                x = 0
                y += row_height + 4
            b.setText(b.fontMetrics().elidedText(b.accessibleName(), Qt.TextElideMode.ElideRight, w - 10))
            b.setGeometry(x, y, w, 21)
            row_height = 21
            x += w + 5
        return y + row_height + (4 if row_height else 0)

    def paintEvent(self, event):
        if not self._theme:
            return
        t = self._theme
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(t.rule), .8))
        p.setBrush(QColor(t.chip))
        p.drawRoundedRect(self._segment_rect, 12, 12)
        rect = self._progress_rect
        font = self.font()
        font.setPixelSize(10)
        p.setFont(font)
        p.setPen(QColor(t.muted))
        p.drawText(rect.adjusted(0, 1, 0, -5), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                   self._progress_text)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(t.rule))
        track = QRectF(rect.left(), rect.bottom() - 4, rect.width(), 2)
        p.drawRoundedRect(track, 1, 1)
        p.setBrush(QColor(t.accent))
        track.setWidth(track.width() * self._count / DAILY_GOAL)
        p.drawRoundedRect(track, 1, 1)
        p.end()
