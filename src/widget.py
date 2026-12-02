"""Desktop quote card, glass painting and multi-monitor interaction."""

from datetime import date
from math import cos, tau
from os import getpid
from pathlib import Path
from statistics import median

from PySide6.QtCore import (
    QEasingCurve, QEvent, QPoint, QPointF, QRect, QRectF, QSignalBlocker, QSize, Qt,
    QTimer, QVariantAnimation, Signal,
)
from PySide6.QtGui import (
    QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QPainter, QPen, QPolygonF,
)
from PySide6.QtWidgets import (
    QApplication, QFrame, QGraphicsOpacityEffect, QHBoxLayout,
    QLabel, QScrollArea, QToolButton, QVBoxLayout, QWidget,
)

from .icons import line_icon
from .mascot import MascotWidget
from .particles import Atmosphere, paint_card
from .reading import DetailsPanel, QuoteText, highlighted_html
from .study_controls import PositionStrip, StudyBar
from .themes import SIZES, THEMES, card_stylesheet


def _polygon(*points):
    return QPolygonF([QPointF(x, y) for x, y in points])


def _plain_label(name):
    label = QLabel()
    label.setObjectName(name)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    return label


class _Nameplate(QWidget):
    """Two slanted panels share an angled seam like a visual novel speaker tag."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.level = self.category = ""
        self.theme = None

    def set_labels(self, level, category, theme):
        self.level, self.category, self.theme = level, category, theme
        self.setAccessibleName(" · ".join(filter(None, (level, category))))
        self.update()

    def label_font(self):
        font = self.font()
        font.setWeight(QFont.Weight.DemiBold)
        return font

    def natural_width(self):
        metrics = QFontMetrics(self.label_font(), self)
        return 43 + metrics.horizontalAdvance(self.level) + metrics.horizontalAdvance(self.category)

    def paintEvent(self, event):
        if self.theme is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(self.label_font())
        metrics = painter.fontMetrics()
        level_width = min(metrics.horizontalAdvance(self.level), max(0, self.width() // 2 - 14))
        seam = 24 + level_width
        w = min(self.width() - 1, seam + 18 + metrics.horizontalAdvance(self.category))
        if w < 12:
            return
        t, b, cut = 2., self.height() - 2., 7.
        mid = (b + t) / 2.
        accent = QColor(self.theme.accent)
        rim = QColor(self.theme.accent)
        rim.setAlpha(170)
        painter.setPen(QPen(rim, 1.))
        painter.setBrush(QColor(self.theme.tint))
        painter.drawPolygon(_polygon((cut + 1, t), (w, t), (w - cut, b), (1, b)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        seam = min(seam, w)
        painter.drawPolygon(_polygon((cut + 1, t), (seam, t), (seam - cut, b), (1, b)))
        # Theme accents range from deep raspberry to luminous cyan.
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
                  for v in accent.getRgbF()[:3]]
        luminance = sum(v * weight for v, weight in zip(linear, (.2126, .7152, .0722)))
        ink = QColor("#10151D" if luminance > .21 else "#FFFFFF")
        painter.setPen(QPen(ink, 1.25))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolygon(_polygon((11, mid - 3), (14, mid), (11, mid + 3), (8, mid)))
        align = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        painter.setPen(ink)
        painter.drawText(QRectF(17, 0, level_width + 1, self.height()), align,
                         metrics.elidedText(self.level, Qt.TextElideMode.ElideRight, level_width))
        available = max(0, int(w - seam - 11))
        painter.setPen(QColor(self.theme.text))
        painter.drawText(QRectF(seam + 3, 0, available, self.height()), align,
                         metrics.elidedText(self.category, Qt.TextElideMode.ElideRight, available))


class _GlassSurface(QWidget):
    def __init__(self, card):
        super().__init__(card)
        self.card = card
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        card = self.card
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(card._frame.geometry()).adjusted(.5, .5, -.5, -.5)
        paint_card(painter, rect, card._theme, card.config.opacity / 100, card._atmosphere,
                   sentence=card.sentence)


class _Continuation(QWidget):
    """A small page-turn cue in the bottom margin of the compact card."""

    def __init__(self, frame):
        super().__init__(frame)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedSize(12, 12)
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.setInterval(70)
        self._timer.timeout.connect(self._advance)

    def set_active(self, enabled):
        self.setVisible(enabled)
        if enabled != self._timer.isActive():
            if enabled:
                self._timer.start()
            else:
                self._timer.stop()
                self._phase = 0

    def _advance(self):
        self._phase = (self._phase + 1) % 24
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.window()._theme.accent))
        painter.setOpacity(.78)
        y = 3 + (1 - cos(tau * self._phase / 24))
        painter.drawPolygon(_polygon((2, y), (10, y), (6, y + 4)))


class _DesktopHitTest:
    """Recover hover over transparent pixels while respecting native window order."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes

        self.ctypes = ctypes
        self.point_type = wintypes.POINT
        self.rect_type = wintypes.RECT
        self.api = ctypes.WinDLL("user32", use_last_error=True)
        signatures = (
            ("GetCursorPos", [ctypes.POINTER(wintypes.POINT)], wintypes.BOOL),
            ("WindowFromPoint", [wintypes.POINT], wintypes.HWND),
            ("GetAncestor", [wintypes.HWND, wintypes.UINT], wintypes.HWND),
            ("GetWindow", [wintypes.HWND, wintypes.UINT], wintypes.HWND),
            ("SetWindowPos", [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                              ctypes.c_int, ctypes.c_int, wintypes.UINT], wintypes.BOOL),
            ("GetDesktopWindow", [], wintypes.HWND),
            ("GetClassNameW", [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int], ctypes.c_int),
            ("GetClientRect", [wintypes.HWND, ctypes.POINTER(wintypes.RECT)], wintypes.BOOL),
            ("ClientToScreen", [wintypes.HWND, ctypes.POINTER(wintypes.POINT)], wintypes.BOOL),
            ("ScreenToClient", [wintypes.HWND, ctypes.POINTER(wintypes.POINT)], wintypes.BOOL),
            ("GetWindowThreadProcessId", [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)], wintypes.DWORD),
            ("GetDC", [wintypes.HWND], wintypes.HDC),
            ("ReleaseDC", [wintypes.HWND, wintypes.HDC], ctypes.c_int),
        )
        for name, args, result in signatures:
            function = getattr(self.api, name)
            function.argtypes = args
            function.restype = result
        self.get_pixel = ctypes.WinDLL("gdi32", use_last_error=True).GetPixel
        self.get_pixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
        self.get_pixel.restype = wintypes.DWORD
        self.pid_type = wintypes.DWORD

    def set_layer(self, hwnd, topmost):
        # HWND_BOTTOM also removes a window from the topmost band. Preserve the
        # position, size, visibility, and foreground window throughout the swap.
        insert_after = -1 if topmost else 1  # HWND_TOPMOST / HWND_BOTTOM
        self.api.SetWindowPos(hwnd, insert_after, 0, 0, 0, 0, 0x0013)  # NOSIZE | NOMOVE | NOACTIVATE

    def _is_desktop(self, root):
        name = self.ctypes.create_unicode_buffer(256)
        self.api.GetClassNameW(root, name, len(name))
        return root == self.api.GetDesktopWindow() or name.value in ("Progman", "WorkerW")

    def exposed(self, hwnd, desktop_mode):
        # WindowFromPoint takes physical screen coordinates; Qt's logical
        # coordinates were already used to check the local reading rectangle.
        point = self.point_type()
        if not self.api.GetCursorPos(self.ctypes.byref(point)):
            return False
        return self._exposed_at(point, hwnd, desktop_mode)

    def _exposed_at(self, point, hwnd, desktop_mode):
        hit = self.api.WindowFromPoint(point)
        if not hit:
            return False
        root = self.api.GetAncestor(hit, 2)  # GA_ROOT
        if root == hwnd:
            return True
        if desktop_mode:
            return self._is_desktop(root)
        # An alpha-zero pixel can give us the app underneath our topmost window.
        # If a different topmost window covers us, its predecessors exclude us.
        seen = set()
        while root and root not in seen:
            seen.add(root)
            root = self.api.GetWindow(root, 3)  # GW_HWNDPREV
            if root == hwnd:
                return True
        return False

    def _backing_pixel(self, point, card_hwnd):
        # Some Windows sessions give the screen DC an empty clip region.
        # In that case use only the visible shell or our own backing window.
        window = self.api.WindowFromPoint(point)
        root = self.api.GetAncestor(window, 2) if window else None
        if not root or root == card_hwnd:
            return 0xFFFFFFFF
        pid = self.pid_type()
        self.api.GetWindowThreadProcessId(root, self.ctypes.byref(pid))
        if pid.value != getpid() and not self._is_desktop(root):
            return 0xFFFFFFFF
        local = self.point_type(point.x, point.y)
        if not self.api.ScreenToClient(window, self.ctypes.byref(local)):
            return 0xFFFFFFFF
        dc = self.api.GetDC(window)
        if not dc:
            return 0xFFFFFFFF
        try:
            return self.get_pixel(dc, local.x, local.y)
        finally:
            self.api.ReleaseDC(window, dc)

    def background_luminance(self, hwnd, desktop_mode, size, frame):
        """Read five padding pixels in native coordinates, discarding the RGB samples."""
        client, origin = self.rect_type(), self.point_type()
        if not (self.api.GetClientRect(hwnd, self.ctypes.byref(client)) and
                self.api.ClientToScreen(hwnd, self.ctypes.byref(origin))):
            return None
        scale_x = client.right / max(1, size.width())
        scale_y = client.bottom / max(1, size.height())
        left, right = frame.left() + 5, frame.right() - 5
        center = frame.center()
        sites = ((left, frame.top() + 19), (right, frame.top() + 19),
                 (left, center.y()), (right, center.y()), (center.x(), frame.bottom() - 3))
        levels = []
        dc = self.api.GetDC(None)
        try:
            for x, y in sites:
                point = self.point_type(origin.x + round(x * scale_x), origin.y + round(y * scale_y))
                if not self._exposed_at(point, hwnd, desktop_mode):
                    continue
                rgb = self.get_pixel(dc, point.x, point.y) if dc else 0xFFFFFFFF
                if rgb == 0xFFFFFFFF:
                    rgb = self._backing_pixel(point, hwnd)
                if rgb == 0xFFFFFFFF:  # CLR_INVALID
                    continue
                channels = [(rgb >> shift & 255) / 255 for shift in (0, 8, 16)]
                linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels]
                levels.append(sum(v * weight for v, weight in zip(linear, (.2126, .7152, .0722))))
        finally:
            if dc:
                self.api.ReleaseDC(None, dc)
        return median(levels) if len(levels) >= 3 else None


class CardWidget(QWidget):
    next_requested = Signal()
    pin_requested = Signal()
    favorite_requested = Signal()
    mastered_requested = Signal()
    speech_requested = Signal()
    speech_cancel_requested = Signal()
    position_saved = Signal(int, int)
    mascot_file_changed = Signal(str)

    study_completed = Signal(str)

    CARD_WIDTH = 416
    SHADOW_MARGIN = 14
    MASCOT_EXTENSION = 54
    SCREEN_MARGIN = 24
    SNAP_DISTANCE = 12
    INSET_X, INSET_Y = 6, 6
    BODY_X = 14
    ANIMATION_MS = 220

    def __init__(self, config):
        super().__init__()
        self.config = config
        self.sentence = None
        self.view_mode = "template"
        self.example_index = 0
        self._speaking = False
        self.recall_enabled = self.answer_revealed = False
        self._height_origin = None
        self._pending_burst = None
        self._last_hover_point = None
        self._quote_hover = False
        self._anchor = QPoint()
        self._expanded = False
        self._progress = 0.0
        self._wallpaper_bright = None
        self._drag_offset = None
        self._dragged = False
        self._mode = None
        self._collapsed_height = self._expanded_height = 1
        self._collapsed_scroll = self._expanded_scroll = False
        self._native_hit = _DesktopHitTest() if QGuiApplication.platformName() == "windows" else None
        self.setAcceptDrops(True)
        self.setWindowTitle("CET-Corner · 四六级桌角金句")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self._glass = _GlassSurface(self)
        self._glass_effect = QGraphicsOpacityEffect(self._glass)
        self._glass.setGraphicsEffect(self._glass_effect)
        self._atmosphere = Atmosphere(self)
        self._atmosphere.changed.connect(self._glass.update)
        self._frame = QFrame(self)
        self._frame.setObjectName("card")
        self._scroll = QScrollArea(self._frame)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidgetResizable(False)
        self._scroll.viewport().setAutoFillBackground(False)
        self._scroll.verticalScrollBar().valueChanged.connect(self._glass.update)
        self._content = QWidget()
        self._scroll.setWidget(self._content)
        self._content.setAutoFillBackground(False)
        self._column = QVBoxLayout(self._content)
        self._column.setContentsMargins(self.BODY_X, 9, self.BODY_X, 13)
        self._column.setSpacing(0)
        self._column.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._header = QWidget()
        self._header.installEventFilter(self)
        self._header_effect = QGraphicsOpacityEffect(self._header)
        self._header.setGraphicsEffect(self._header_effect)
        self._nameplate = _Nameplate(self._header)
        self._position_strip = PositionStrip(self._header)
        self._pattern = _plain_label("technique")
        self._pattern.setParent(self._header)
        self._countdown = _plain_label("countdown")
        self._countdown.setParent(self._header)
        self._countdown.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        self._tools = QWidget(self._header)
        strip = QHBoxLayout(self._tools)
        strip.setContentsMargins(0, 0, 0, 0)
        strip.setSpacing(5)
        self._pin = self._header_button(strip, self.pin_requested.emit)
        self._next = self._header_button(strip, self.next_requested.emit)
        self._next.setAccessibleName("换一句")
        self._next.setToolTip("换到下一条句式")
        self._column.addWidget(self._header)

        self._study_bar = StudyBar()
        self._mode_buttons = self._study_bar.mode_buttons
        self._example_buttons = self._study_bar.example_buttons
        self._reveal_button = self._study_bar.reveal_button
        self._study_bar.mode_selected.connect(self.set_view_mode)
        self._study_bar.example_selected.connect(self.select_example)
        self._study_bar.reveal_requested.connect(self.reveal_answer)
        self._study_effect = QGraphicsOpacityEffect(self._study_bar)
        self._study_bar.setGraphicsEffect(self._study_effect)
        self._column.addWidget(self._study_bar)
        self._english = QuoteText()
        self._english.entered.connect(self._enter_quote)
        self._column.addWidget(self._english)
        self._details = DetailsPanel()
        self._details.next_requested.connect(self.next_requested)
        self._details.copy_requested.connect(self._copy)
        self._details.recall_requested.connect(self.set_recall_enabled)
        self._details.favorite_requested.connect(self.favorite_requested)
        self._details.mastered_requested.connect(self.mastered_requested)
        self._details.speech_requested.connect(self.speech_requested)
        self._details_effect = QGraphicsOpacityEffect(self._details)
        self._details.setGraphicsEffect(self._details_effect)
        self._column.addSpacing(0)
        self._details_gap = self._column.itemAt(self._column.count() - 1).spacerItem()
        self._column.addWidget(self._details)

        self._continuation = _Continuation(self._frame)
        self._mascot = MascotWidget(self)
        self._toast = _plain_label("toast")
        self._toast.setParent(self._frame)
        self._toast.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._toast.setWordWrap(True)
        self._toast.hide()
        self._toast_timer = self._timer(self._toast.hide)
        self._enter_timer = self._timer(lambda: self._set_expanded(True))
        self._leave_timer = self._timer(self._finish_leave)
        self._popup_timer = self._timer(self._resume_hover)
        self._hover_watch = QTimer(self)
        self._hover_watch.setInterval(85)
        self._hover_watch.timeout.connect(self._check_native_hover)
        self._sample_after_move = self._timer(self._sample_wallpaper)
        self._wallpaper_watch = QTimer(self)
        self._wallpaper_watch.setInterval(3500)
        self._wallpaper_watch.timeout.connect(self._sample_wallpaper)

        self._animation = QVariantAnimation(self)
        self._animation.setDuration(self.ANIMATION_MS)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._set_progress)
        self._quote_animation = QVariantAnimation(self)
        self._quote_animation.setDuration(300)
        self._quote_animation.setStartValue(0.)
        self._quote_animation.setEndValue(1.)
        self._quote_animation.valueChanged.connect(self._quote_reveal)

        self._entrance = self._transition(160, self._hero_frame)
        self._unmask = self._transition(170, self._english.set_answer_progress)
        app = QApplication.instance()
        for screen in app.screens():
            self._watch_screen(screen)
        app.screenAdded.connect(self._watch_screen)
        app.screenRemoved.connect(self._screens_changed)
        self.apply_settings()
        self.restore_position()

    def _transition(self, duration, callback):
        animation = QVariantAnimation(self)
        animation.setDuration(duration)
        animation.setStartValue(0.)
        animation.setEndValue(1.)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.valueChanged.connect(callback)
        return animation

    def _header_button(self, layout, callback):
        button = QToolButton(self._tools)
        button.setObjectName("headerAction")
        button.setFixedSize(26, 26)
        button.setIconSize(QSize(14, 14))
        button.setAutoRaise(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def _timer(self, callback):
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(callback)
        return timer

    def _watch_screen(self, screen):
        screen.availableGeometryChanged.connect(self._screens_changed)
        screen.geometryChanged.connect(self._screens_changed)
        screen.logicalDotsPerInchChanged.connect(self._screens_changed)
        if self._mode is not None:
            self._screens_changed()

    def _screens_changed(self, *_):
        QTimer.singleShot(0, self.restore_position)

    def apply_settings(self):
        if self.config.window_mode != self._mode:
            self._mode = self.config.window_mode
            layer = (Qt.WindowType.WindowStaysOnTopHint if self._mode == "top"
                     else Qt.WindowType.WindowStaysOnBottomHint)
            flags = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | layer
            if self.windowHandle() is None:
                self.setWindowFlags(flags)
            else:
                # QWidget.setWindowFlags reparents and hides a visible widget.
                # Updating its existing QWindow preserves hover, focus and scroll.
                self.windowHandle().setFlags(flags)
                self.overrideWindowFlags(flags)
                if self._native_hit:
                    self._native_hit.set_layer(int(self.winId()), self._mode == "top")
        self._floating = getattr(self.config, "surface_style", "floating") == "floating"
        self._theme = THEMES[self.config.theme_key]
        self._mascot.setVisible(self.config.show_mascot)
        self._mascot.configure(self._theme, self.config.mascot_file)
        self._sizes = SIZES.get(self.config.font_size, SIZES["medium"])
        self.setStyleSheet(card_stylesheet(self._theme, self.config.opacity, self._sizes[2]))
        self._header.setCursor(Qt.CursorShape.ArrowCursor if self.config.locked else Qt.CursorShape.SizeAllCursor)
        pinned = self._mode == "top"
        self._pin.setIcon(line_icon("pin_filled" if pinned else "pin", self._theme.accent if pinned else self._theme.muted, 16))
        self._pin.setAccessibleName("贴在桌面" if pinned else "置顶悬浮")
        self._pin.setToolTip("取消置顶，贴在桌面" if pinned else "置顶卡片，显示在其他窗口上方")
        self._next.setIcon(line_icon("refresh", self._theme.muted, 16))
        if self.config.locked:
            self._drag_offset = None
            self._dragged = False
        self.set_sentence(self.sentence)
        self._sync_hover_watch()

    def set_sentence(self, sentence, *, new_day=False):
        previous = self.sentence
        different_id = (sentence.id if sentence else None) != (previous.id if previous else None)
        changed = sentence is not None and (different_id or new_day)
        reset = changed or not sentence or self.example_index >= len(sentence.examples)
        index = self.example_index if self.view_mode == "example" and not reset else 0
        upcoming = sentence.examples[index].en if sentence and sentence.examples else ""
        if different_id or upcoming != self.spoken_example() or (
                reset and self.view_mode == "example" and self.example_index != 0):
            self._cancel_speech()
        self.sentence = sentence
        if reset:
            self.view_mode = "template"
            self.example_index = 0
            self.answer_revealed = False
            self._scroll.verticalScrollBar().setValue(0)
        if sentence is None:
            self._expanded = False
            self._progress = 0.
            self._animation.stop()
        self._nameplate.set_labels(sentence.level if sentence else "句库筛选",
                                   sentence.category if sentence else "", self._theme)
        self._position_strip.configure(sentence.position if sentence else None, self._theme)
        name = sentence.pattern_name if sentence else ""
        self._pattern.setAccessibleName(name)
        self._pattern.setToolTip(name)
        self._pattern.setStyleSheet(f"color: {self._theme.slot}; background: {self._theme.chip};"
                                    "border-radius: 5px; padding: 0 5px;")
        self.refresh_study_progress()
        self._render_view(animate=changed and previous is not None)
        self.refresh_countdown()

    def spoken_example(self):
        if not self.sentence or not self.sentence.examples:
            return ""
        index = self.example_index if self.view_mode == "example" else 0
        return self.sentence.examples[index].en

    def set_speaking(self, speaking):
        self._speaking = bool(speaking)
        self._details.set_speaking(self._speaking)
        self._mascot.set_speaking(self._speaking)

    def _cancel_speech(self):
        if self._speaking:
            self.speech_cancel_requested.emit()
            self.set_speaking(False)

    def _active_text(self):
        s = self.sentence
        if self.view_mode == "example" and s.examples:
            example = s.examples[self.example_index]
            return example.en, example.zh
        return s.template, s.template_zh or s.zh

    def _render_view(self, *, animate=False):
        sentence = self.sentence
        text, translation = self._active_text() if sentence else (None, None)
        template = self.view_mode == "template"
        self._english.set_sentence(sentence, self._theme, self._sizes, self._floating,
                                   text=text, template=template)
        self._unmask.stop()
        self._english.set_answer_progress(0. if self._masked() else 1.)
        self._details.set_sentence(sentence, self._theme, self._sizes,
                                   bool(sentence and sentence.id in self.config.favorites),
                                   bool(sentence and sentence.id in self.config.mastered),
                                   translation=translation, recall=self.recall_enabled, template=template)
        self._sync_study_bar()
        self._entrance.stop()
        self._quote_animation.stop()
        self._height_origin = self.height() if animate and self.isVisible() else None
        if self._height_origin is not None:
            self._english.set_entrance(0.)
            self._entrance.start()
            if self.config.typewriter_enabled:
                self._quote_reveal(0.)
                self._quote_animation.start()
            else:
                self._quote_reveal(1.)
        else:
            self._english.set_entrance(1.)
            self._quote_reveal(1.)
        self._layout_card()
        self._last_hover_point = QCursor.pos()
        self._quote_hover = self._english.visibleRegion().contains(
            self._english.mapFromGlobal(self._last_hover_point))

    def _hero_frame(self, fraction):
        self._english.set_entrance(fraction)
        if fraction >= 1.:
            self._height_origin = None
        self._set_progress(self._progress)

    def _sync_study_bar(self):
        self._study_bar.configure(self.sentence, self.view_mode, self.example_index,
                                  self.recall_enabled and bool(self._english._mask_spans),
                                  self.answer_revealed, self._theme, self._sizes[2])

    def set_view_mode(self, mode):
        if not self.sentence or mode not in ("template", "example") or mode == self.view_mode:
            if mode == self.view_mode:
                self._mode_buttons[mode].setChecked(True)
            return
        if self.example_index != 0:
            self._cancel_speech()
        self.view_mode = mode
        self.answer_revealed = False
        self._render_view(animate=True)
        self.celebrate(mode)

    def select_example(self, index):
        if self.sentence is None or not 0 <= index < len(self.sentence.examples):
            return
        if self.view_mode == "example" and self.example_index == index:
            self._example_buttons[index].setChecked(True)
            return
        if index != (self.example_index if self.view_mode == "example" else 0):
            self._cancel_speech()
        self.example_index = index
        self.view_mode = "example"
        self.answer_revealed = False
        self._render_view(animate=True)
        self.celebrate("example")

    def set_recall_enabled(self, enabled):
        if not self.sentence or self.recall_enabled == bool(enabled):
            return
        self.recall_enabled = bool(enabled)
        self.answer_revealed = False
        self._render_view()
        if self.recall_enabled and not self._english._mask_spans:
            self.notify("此骨架只有填空槽，请切换到真题套用抽背", 2000)

    def _masked(self):
        return bool(self.sentence and self.recall_enabled and not self.answer_revealed
                    and self._english._mask_spans)

    def _enter_quote(self):
        # A stationary pointer may receive an enter event as the layout moves
        # beneath it. Only an actual pointer entry counts as deliberate recall.
        here = QCursor.pos()
        if self._last_hover_point != here:
            self.reveal_answer()
        self._quote_hover = True
        self._last_hover_point = here

    def reveal_answer(self):
        if not self._masked():
            return
        self.answer_revealed = True
        self._sync_study_bar()
        self._layout_card()
        self._unmask.stop()
        if self.isVisible():
            self._unmask.start()
        else:
            self._english.set_answer_progress(1.)
        self.celebrate("reveal")
        self.study_completed.emit(self.sentence.id)

    def refresh_study_progress(self):
        self._study_bar.set_progress(self.config.streak, len(self.config.daily_ids))

    def _quote_reveal(self, value):
        self._english.set_typewriter_progress(value)

    def refresh_countdown(self):
        today = date.today()
        # Always use English month names, independent of Windows UI locale.
        months = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
        text = f"{months[today.month - 1]} {today.day:02d}"
        if self.config.show_countdown and self.config.exam_date:
            try:
                days = (date.fromisoformat(self.config.exam_date) - today).days
            except (TypeError, ValueError):
                pass
            else:
                if days > 0:
                    text = f"距四六级 {days} 天"
                else:
                    text = "今日四六级" if days == 0 else "考试已结束"
        self._countdown.setToolTip(text)
        self._countdown.setAccessibleName(text)
        self._layout_card()

    def reload_mascot(self):
        self._mascot.reload(self.config.mascot_file)

    def celebrate(self, reason):
        if reason in ("goal", "mastered") and self.isVisible() and self.config.particles_enabled:
            if self._atmosphere.enabled:
                self._atmosphere.celebrate(goal=reason == "goal")
            elif self.sentence:
                # A reveal can count before the floating card's hover delay
                # elapses. Start the burst when the first glass frame is visible.
                self._pending_burst = reason
                self._set_expanded(True)
        if self._mascot.isVisible():
            topic = self.sentence.examples[self.example_index].topic if reason == "example" and self.sentence else None
            self._mascot.celebrate(reason, sentence=self.sentence, topic=topic)

    @staticmethod
    def _dropped_image(mime):
        urls = mime.urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            path = Path(urls[0].toLocalFile())
            if path.suffix.lower() in (".png", ".gif", ".webp") and path.is_file():
                return path
        return None

    def dragEnterEvent(self, event):
        if not event.possibleActions() & Qt.DropAction.CopyAction:
            event.ignore()
        elif self._dropped_image(event.mimeData()) is not None:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        elif event.mimeData().hasUrls():
            self.notify("请拖入一张本地 PNG、GIF 或 WebP 图片")
            event.ignore()

    def dropEvent(self, event):
        path = self._dropped_image(event.mimeData())
        if path is None or not event.possibleActions() & Qt.DropAction.CopyAction:
            event.ignore()
            return
        try:
            selected = self._mascot.install_file(path)
        except (OSError, ValueError) as exc:
            self.notify(str(exc), 2400)
            event.ignore()
            return
        self.config.mascot_file = selected
        if not self.config.show_mascot:
            self.config.show_mascot = True
            self.apply_settings()
            self._mascot.celebrate("drop")
        self.mascot_file_changed.emit(selected)
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

    def dragMoveEvent(self, event):
        # The drag already passed the file check on entry; modifiers can change
        # during a drag, but importing an image always leaves the original intact.
        if event.possibleActions() & Qt.DropAction.CopyAction:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def _copy(self, whole):
        s = self.sentence
        if s is None:
            return
        text, _ = self._active_text()
        if whole:
            examples = "\n\n".join(f"{e.topic}\n{e.en}\n{e.zh}" for e in s.examples)
            text = (f"{s.level} · {s.category}\n{s.pattern_name}\n\n万能骨架\n{s.template}\n{s.template_zh}\n\n"
                    f"真题套用\n{examples}\n\n加分短语\n{'、'.join(s.highlights)}\n\n"
                    f"考场用法\n{s.tip}\n\n适用话题\n{'、'.join(s.topics)}")
        QGuiApplication.clipboard().setText(text)
        self.notify("已复制全套" if whole else "已复制" + ("模板" if self.view_mode == "template" else "范例"))

    def notify(self, message, duration=1200):
        self._toast.setText(message)
        self._toast.show()
        self._toast.raise_()
        self._place_toast()
        self._toast_timer.start(duration)

    def _place_toast(self):
        if not self._toast.isHidden():
            frame = self._frame.rect()
            limit = max(1, frame.width() - 32)
            self._toast.setFixedWidth(min(limit, self._toast.fontMetrics().horizontalAdvance(self._toast.text()) + 24))
            height = max(self._toast.sizeHint().height(), self._toast.heightForWidth(self._toast.width()))
            self._toast.resize(self._toast.width(), min(frame.height(), height))
            self._toast.move((frame.width() - self._toast.width()) // 2, max(0, frame.height() - height - 9))

    def _hover_intent(self, inside):
        if self._drag_offset is not None:
            return
        if QApplication.activePopupWidget() is not None:
            self._enter_timer.stop()
            self._leave_timer.stop()
            if not self._popup_timer.isActive():
                self._popup_timer.start(180)
            return
        self._mascot.set_hovered(inside and self.config.show_mascot)
        start, stop, delay = ((self._enter_timer, self._leave_timer, 150) if inside else
                              (self._leave_timer, self._enter_timer, 320))
        stop.stop()
        if not inside and not self._expanded and self.answer_revealed:
            self._reset_recall()
        if self._expanded != inside and not start.isActive() and self.sentence:
            start.start(delay)

    def _inside_hover_area(self, point):
        if self._frame.geometry().contains(point):
            return True
        if self._mascot.isHidden():
            return False
        # Include transparent sprite pixels and the short bridge down to the rim.
        perch = self._mascot.geometry().adjusted(-4, 0, 4, 0)
        perch.setBottom(max(perch.bottom(), self._frame.y() + 2))
        return perch.contains(point)

    def _cursor_inside(self):
        if not self._inside_hover_area(self.mapFromGlobal(QCursor.pos())):
            return False
        if self._native_hit:
            return self._native_hit.exposed(int(self.winId()), self._mode == "desktop")
        return self.underMouse()

    def _check_native_hover(self):
        inside = self._cursor_inside()
        self._hover_intent(inside)
        point = QCursor.pos()
        # Windows layered windows pass alpha-zero pixels through to the desktop.
        # Recover an actual pointer crossing into the shaped quote in that case.
        in_quote = inside and self._english.visibleRegion().contains(self._english.mapFromGlobal(point))
        if point != self._last_hover_point and in_quote and not self._quote_hover:
            self.reveal_answer()
        self._quote_hover = in_quote
        self._last_hover_point = point

    def _finish_leave(self):
        if self._cursor_inside() or QApplication.activePopupWidget():
            self._resume_hover()
        else:
            self._set_expanded(False)

    def _resume_hover(self):
        self._check_native_hover()

    def _sync_hover_watch(self):
        # Native layered windows pass alpha-zero pixels to whatever is below.
        # Poll even in resident mode because the character extends beyond the card.
        if self.isVisible() and (self._native_hit or self.config.show_mascot):
            if not self._hover_watch.isActive():
                self._hover_watch.start()
        else:
            self._hover_watch.stop()
        self._sync_wallpaper_watch()

    def _sync_wallpaper_watch(self):
        if self._native_hit and self.isVisible() and self._floating and not self._expanded and self._progress == 0.:
            if not self._wallpaper_watch.isActive():
                self._wallpaper_watch.start()
                self._sample_after_move.start(80)
        else:
            self._wallpaper_watch.stop()
            self._sample_after_move.stop()

    def _sample_wallpaper(self):
        if not self._wallpaper_watch.isActive() or QApplication.activePopupWidget() is not None or self._toast.isVisible():
            return
        level = self._native_hit.background_luminance(
            int(self.winId()), self._mode == "desktop", self.size(), self._frame.geometry())
        if level is None:
            return
        # Hysteresis prevents letters changing colour on small wallpaper movements.
        threshold = .19 if self._wallpaper_bright is None else (.15 if self._wallpaper_bright else .23)
        self._set_wallpaper_bright(level > threshold)

    def _set_wallpaper_bright(self, bright):
        if self._wallpaper_bright == bright:
            return
        self._wallpaper_bright = bright
        self._english.set_wallpaper_bright(bright)

    def moveEvent(self, event):
        super().moveEvent(event)
        if self._wallpaper_watch.isActive():
            self._sample_after_move.start(90)

    def enterEvent(self, event):
        if self._hover_watch.isActive():
            self._check_native_hover()
        else:
            self._hover_intent(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._hover_watch.isActive():
            self._check_native_hover()
        else:
            self._hover_intent(False)
        super().leaveEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_hover_watch()
        QTimer.singleShot(0, self._layout_card)

    def hideEvent(self, event):
        self._cancel_speech()
        self._hover_watch.stop()
        self._wallpaper_watch.stop()
        self._sample_after_move.stop()
        self._enter_timer.stop()
        self._leave_timer.stop()
        self._popup_timer.stop()
        self._toast_timer.stop()
        self._toast.hide()
        self._animation.stop()
        self._quote_animation.stop()
        self._entrance.stop()
        self._height_origin = None
        self._pending_burst = None
        self._english.set_entrance(1.)
        self._quote_reveal(1.)
        self._reset_recall()
        self._expanded = False
        self._drag_offset = None
        self._dragged = False
        self._set_progress(0.)
        self._atmosphere.set_active(self._theme, False)
        self._continuation.set_active(False)
        self._mascot.set_hovered(False)
        super().hideEvent(event)

    def _reset_recall(self):
        self._unmask.stop()
        if self.recall_enabled and self.answer_revealed:
            self.answer_revealed = False
            self._english.set_answer_progress(0. if self._masked() else 1.)
            self._sync_study_bar()
            self._layout_card()

    def _set_expanded(self, expanded):
        if self.sentence is None or self._drag_offset is not None or self._expanded == expanded:
            return
        self._animation.stop()
        self._expanded = expanded
        target = float(expanded)
        if not expanded:
            self._reset_recall()
            self._scroll.verticalScrollBar().setValue(0)
        if self.isVisible() and target != self._progress:
            start = self._progress
            # Updating a stopped QVariantAnimation still emits values at its old
            # playhead. Reconfigure it atomically before resuming from this frame.
            with QSignalBlocker(self._animation):
                self._animation.setDuration(max(1, round(self.ANIMATION_MS * abs(target - start))))
                self._animation.setStartValue(start)
                self._animation.setEndValue(target)
                self._animation.setCurrentTime(0)
            self._animation.start()
        else:
            self._set_progress(target)

    def _measure(self, viewport_width):
        width = max(1, viewport_width - 2 * self.BODY_X)
        self._content.setFixedWidth(viewport_width)
        self._content.ensurePolished()
        for child in self._content.findChildren(QWidget):
            child.ensurePolished()
        self._english.fit_width(width)
        self._details.fit_width(width)
        self._header_height = self._arrange_header(width)
        self._study_height = self._study_bar.fit_width(width) + 4 if self.sentence else 0
        margins = self._column.contentsMargins()
        body = margins.top() + self._english.height() + margins.bottom()
        outer = 2 * self.SHADOW_MARGIN + self._extension + self.INSET_Y + body
        header = self._header_height + 7 + self._study_height
        collapsed = outer + self._compact_top + (0 if self._floating else header)
        expanded = outer + self._expanded_top + header
        if self.sentence:
            expanded += 6 + self._details.height()
        return collapsed, expanded

    def _arrange_header(self, width):
        row = max(26, self._countdown.fontMetrics().height() + 4)
        gap = 10
        header_top = self._expanded_top + self._column.contentsMargins().top()
        clearance = max(0, self._clear_top + 8 - header_top) if self.config.show_mascot else 0
        mascot_x = self._outer_width - self.SHADOW_MARGIN - 8 - self._mascot.width()
        header_x = self.SHADOW_MARGIN + self.INSET_X + self.BODY_X
        lane = min(width, max(1, mascot_x - header_x - gap)) if clearance else width
        plate = min(width, self._nameplate.natural_width())
        stage = min(57, width)
        y = 0
        if lane < min(width, plate + gap + stage):
            y, lane = clearance, width
        self._nameplate.setGeometry(0, y, plate, row)
        stage_x = plate + gap
        if stage_x + stage > lane:
            stage_x = 0
            y += row + 2
        self._position_strip.setGeometry(stage_x, y + (row - 19) // 2, stage, 19)

        y += row + 3
        lane = lane if y < clearance else width
        pattern = self._pattern.toolTip()
        pattern_width = min(width, self._pattern.fontMetrics().horizontalAdvance(pattern) + 13) if pattern else 0
        date_width = self._countdown.fontMetrics().horizontalAdvance(self._countdown.toolTip()) + 3
        tools = self._tools.layout().sizeHint().width()
        pair = date_width + gap + tools
        wanted = pattern_width + (gap if pattern_width else 0) + pair
        if wanted > lane and y < clearance:
            y, lane = clearance, width
        self._pattern.setGeometry(0, y + 2, pattern_width, row - 4)
        self._pattern.setText(self._pattern.fontMetrics().elidedText(
            pattern, Qt.TextElideMode.ElideRight, max(0, pattern_width - 10)))
        self._pattern.setVisible(bool(pattern))
        if pattern and wanted > lane:
            y += row + 2
            lane = width if y >= clearance else lane
        date_width = min(date_width, lane)
        tools_separate = pair > lane
        date_right = lane if tools_separate else lane - tools - gap
        self._countdown.setGeometry(date_right - date_width, y, date_width, row)
        self._countdown.setText(self._countdown.fontMetrics().elidedText(
            self._countdown.toolTip(), Qt.TextElideMode.ElideRight, date_width))
        if tools_separate:
            y += row + 2
        self._tools.setGeometry(max(0, lane - tools), y + (row - 26) // 2, tools, 26)
        return y + row

    def _place_header(self, progress, glass):
        self._header.setFixedHeight(round((self._header_height + 7) * glass))
        self._header.setVisible(glass > 0.)
        self._header_effect.setOpacity(glass)
        self._header_effect.setEnabled(0. < glass < 1.)
        study_visible = self.sentence is not None and glass > 0.
        self._study_bar.setVisible(study_visible)
        self._study_bar.setFixedHeight(round(self._study_height * glass))
        self._study_effect.setOpacity(glass)
        self._study_effect.setEnabled(0. < glass < 1.)
        self._tools.setVisible(progress > 0.)
        self._tools.setEnabled(self._expanded and progress > .5)

    def _screen(self):
        for screen in QGuiApplication.screens():
            if screen.availableGeometry().contains(self._anchor):
                return screen
        return QGuiApplication.primaryScreen()

    def _layout_card(self, *, validate_saved_position=False):
        screen = self._screen()
        if screen is None:
            return
        area = screen.availableGeometry()
        # Qt may still report the old monitor's transient native width while a
        # screen-change event is queued. Measure from the target logical width.
        self._outer_width = min(self.CARD_WIDTH + 2 * self.SHADOW_MARGIN, area.width())
        self._extension = self.MASCOT_EXTENSION if self.config.show_mascot else 0
        self._clear_top = (max(self.INSET_Y, self._mascot.height() - self.SHADOW_MARGIN - self._extension)
                           if self.config.show_mascot else self.INSET_Y)
        self._expanded_top = self._clear_top if self._outer_width < 270 else self.INSET_Y
        self._compact_top = self._clear_top if self._floating else self._expanded_top
        viewport = max(1, self._outer_width - 2 * (self.SHADOW_MARGIN + self.INSET_X))
        collapsed, expanded = self._measure(viewport)
        # Reserve the scrollbar's width across the animation. This prevents the
        # English paragraph from rewrapping when study notes reach the screen edge.
        if expanded > area.height():
            self._compact_top = self._expanded_top = self._clear_top
            viewport = max(1, viewport - self._scroll.verticalScrollBar().sizeHint().width())
            collapsed, expanded = self._measure(viewport)
        self._collapsed_scroll = collapsed > area.height()
        self._expanded_scroll = expanded > area.height()
        self._collapsed_height = min(collapsed, area.height())
        self._expanded_height = min(expanded, area.height())
        if validate_saved_position and not area.contains(QRect(self._anchor, QSize(self._outer_width, self._collapsed_height))):
            # Validate before any move. A move to the clamped edge followed by a
            # second move can queue native geometry changes on different scales.
            self._anchor = self._top_right()
            if self._screen() != screen:
                self._layout_card()
                return
        self._set_progress(self._progress)

    def _set_progress(self, progress):
        self._progress = progress
        glass = progress if self._floating else 1.
        self._glass.setVisible(glass > 0.)
        self._glass_effect.setOpacity(glass)
        self._english.set_glass_progress(glass)
        # Disable settled effects so scrolling and glyph rendering stay native.
        self._glass_effect.setEnabled(0. < glass < 1.)
        self._details_effect.setOpacity(progress)
        self._details_effect.setEnabled(progress < 1.)
        self._place_header(progress, glass)
        details = progress > 0. and self.sentence is not None
        self._details.setVisible(details)
        self._details.setEnabled(self._expanded)
        margins = self._column.contentsMargins()
        # The document keeps its entire shaped paragraphs throughout the reveal.
        # Only the viewport clips them, including on very short monitors.
        self._details_gap.changeSize(0, 6 if details else 0)
        self._column.invalidate()
        body = (margins.top() + self._header.height() + self._study_bar.height()
                + self._english.height() + margins.bottom())
        self._content.setFixedHeight(body + (6 + self._details.height() if details else 0))
        self._column.activate()

        height = round(self._collapsed_height + (self._expanded_height - self._collapsed_height) * progress)
        if self._height_origin is not None:
            height = round(self._height_origin + self._english._entrance * (height - self._height_origin))
        self.setFixedSize(self._outer_width, height)
        outer = QRect(0, 0, self._outer_width, height)
        self._frame.setGeometry(outer.adjusted(self.SHADOW_MARGIN, self.SHADOW_MARGIN + self._extension,
                                              -self.SHADOW_MARGIN, -self.SHADOW_MARGIN))
        self._glass.setGeometry(outer)
        self._glass.update()
        scroll = self._expanded_scroll if progress >= 1. else self._collapsed_scroll
        policy = Qt.ScrollBarPolicy.ScrollBarAlwaysOn if scroll else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        self._scroll.setVerticalScrollBarPolicy(policy)
        scroll_top = round(self._compact_top + progress * (self._expanded_top - self._compact_top))
        self._scroll.setGeometry(self._frame.rect().adjusted(self.INSET_X, scroll_top, -self.INSET_X, -self.INSET_Y))
        self._mascot.move(max(0, self._frame.geometry().right() + 1 - self._mascot.width() - 8), 0)
        self._continuation.move(max(0, self._frame.width() - 31), max(0, self._frame.height() - 17))
        self._continuation.set_active(bool(self.sentence and self.isVisible() and not self._floating
                                           and not self._collapsed_scroll and progress == 0.))
        self._atmosphere.set_active(self._theme, self.isVisible() and glass > 0. and self.config.particles_enabled)
        if self._pending_burst and self._atmosphere.enabled:
            self._atmosphere.celebrate(goal=self._pending_burst == "goal")
            self._pending_burst = None
        screen = self._screen()
        if screen:
            self.move(self._bounded(self._anchor, screen.availableGeometry(), self._outer_width, height))
        self._place_toast()
        self._sync_wallpaper_watch()

    @staticmethod
    def _bounded(point, area, width, height):
        return QPoint(max(area.left(), min(point.x(), area.right() - width + 1)),
                      max(area.top(), min(point.y(), area.bottom() - height + 1)))

    def _top_right(self):
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return QPoint()
        area = screen.availableGeometry()
        outer_width = self.CARD_WIDTH + 2 * self.SHADOW_MARGIN
        margin = max(0, self.SCREEN_MARGIN - self.SHADOW_MARGIN)
        return QPoint(max(area.left(), area.right() + 1 - outer_width - margin),
                      min(area.bottom(), area.top() + margin))

    def restore_position(self):
        saved = self.config.position
        self._anchor = QPoint(*saved) if saved is not None else self._top_right()
        self._layout_card(validate_saved_position=saved is not None)

    def reset_position(self):
        self._anchor = self._top_right()
        self._layout_card()
        self.position_saved.emit(self._anchor.x(), self._anchor.y())

    def eventFilter(self, watched, event):
        if watched is self._header and not self.config.locked:
            kind = event.type()
            if kind == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._drag_offset = event.globalPosition().toPoint() - self.pos()
                self._dragged = False
                self._anchor = self.pos()
                self._animation.stop()
                return True
            if kind == QEvent.Type.MouseMove and self._drag_offset is not None:
                cursor = event.globalPosition().toPoint()
                screen = QGuiApplication.screenAt(cursor) or self._screen()
                if screen:
                    area = screen.availableGeometry()
                    point = self._bounded(cursor - self._drag_offset, area, self.width(), self.height())
                    edges = (area.left(), area.right() - self.width() + 1,
                             area.top(), area.bottom() - self.height() + 1)
                    for edge in edges[:2]:
                        if abs(point.x() - edge) <= self.SNAP_DISTANCE:
                            point.setX(max(area.left(), edge))
                    for edge in edges[2:]:
                        if abs(point.y() - edge) <= self.SNAP_DISTANCE:
                            point.setY(max(area.top(), edge))
                    self._dragged |= point != self.pos()
                    previous_screen = self._screen()
                    self._anchor = point
                    if previous_screen != screen:
                        self._layout_card()
                    else:
                        self.move(point)
                return True
            if kind == QEvent.Type.MouseButtonRelease and self._drag_offset is not None:
                self._drag_offset = None
                if self._dragged:
                    self.position_saved.emit(self.x(), self.y())
                self._set_progress(float(self._expanded))
                self._resume_hover()
                return True
        return super().eventFilter(watched, event)
