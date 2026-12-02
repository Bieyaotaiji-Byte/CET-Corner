"""Measured, native Qt text and study controls for the desktop card."""

from html import escape
from math import ceil
import re

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, QTextBoundaryFinder, Signal
from PySide6.QtGui import (
    QAction, QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF, QTextCharFormat,
    QTextLayout, QTextOption,
)
from PySide6.QtWidgets import QLabel, QLayout, QPushButton, QToolButton, QWidget

from .icons import line_icon


SANS = ["Microsoft YaHei UI", "Segoe UI", "Noto Sans CJK SC", "sans-serif"]
SERIF = ["Georgia", "Cambria", "serif"]
MONO = ["Consolas", "Cascadia Mono", "monospace"]
ACADEMY = ["Trebuchet MS", "Segoe UI", "Microsoft YaHei UI", "sans-serif"]
COMIC = ["Bahnschrift SemiCondensed", "Trebuchet MS", "Segoe UI", "sans-serif"]


def _font(families, pixels, weight=QFont.Weight.Normal):
    font = QFont()
    font.setFamilies(families)
    font.setPixelSize(pixels)
    font.setWeight(weight)
    return font


def _matches(text, phrases):
    spans = []
    for phrase in set(phrases):
        if not phrase:
            continue
        start = text.find(phrase)
        while start >= 0:
            spans.append((start, start + len(phrase)))
            start = text.find(phrase, start + 1)
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def highlighted_html(text: str, phrases, color: str) -> str:
    """Preserve literal casing, escaping and the union of overlapping phrases."""
    parts = []
    previous = 0
    style = f"color:{escape(color, quote=True)};font-weight:600;text-decoration:underline"
    for start, end in _matches(text, phrases):
        parts.append(escape(text[previous:start]))
        parts.append(f'<span style="{style}">{escape(text[start:end])}</span>')
        previous = end
    parts.append(escape(text[previous:]))
    return "".join(parts).replace("\n", "<br>")


def _format_range(start, length, style):
    span = QTextLayout.FormatRange()
    span.start, span.length, span.format = start, length, style
    return span


def _utf16_length(text):
    return len(text.encode("utf-16-le", errors="surrogatepass")) // 2


def _qt_ranges(text, spans, style):
    # QTextLayout indexes UTF-16 units. Python indexes Unicode code points.
    ranges = []
    previous = qt_position = 0
    for start, end in spans:
        qt_position += _utf16_length(text[previous:start])
        length = _utf16_length(text[start:end])
        ranges.append(_format_range(qt_position, length, style))
        previous = end
        qt_position += length
    return ranges


def _mix(start, end, progress):
    a, b = QColor(start), QColor(end)
    return QColor.fromRgbF(*(x + (y - x) * progress for x, y in zip(a.getRgbF(), b.getRgbF())))


def _word_ends(text):
    """Qt returns UTF-16 indices, including correct boundaries around emoji and CJK."""
    encoded = text.encode("utf-16-le")
    finder = QTextBoundaryFinder(QTextBoundaryFinder.BoundaryType.Word, text)
    ends = []
    previous = 0
    while (end := finder.toNextBoundary()) >= 0:
        piece = encoded[previous * 2:end * 2].decode("utf-16-le")
        if ends and (piece.isspace() or piece in (".", ",", "!", "?", "。", "，", "！", "？")):
            ends[-1] = end
        elif not piece.isspace():
            ends.append(end)
        previous = end
    if len(ends) == 1 and len(text) > 16:
        # Long unspaced custom vocabulary still reveals in intact graphemes.
        finder = QTextBoundaryFinder(QTextBoundaryFinder.BoundaryType.Grapheme, text)
        end_of_word = ends[0]
        ends = []
        step = 0
        while (end := finder.toNextBoundary()) >= 0:
            step += 1
            if step % 4 == 0 or end == end_of_word:
                ends.append(end)
    return ends


def _span_rects(layout, spans, visible_end):
    """Intersect shaped UTF-16 ranges with real line boxes after wrapping."""
    first = 0
    for index in range(layout.lineCount()):
        line = layout.lineAt(index)
        start = line.textStart()
        stop = min(visible_end, start + line.textLength())
        if start >= visible_end:
            break
        while first < len(spans) and spans[first].start + spans[first].length <= start:
            first += 1
        if first == len(spans):
            break
        pos = first
        while pos < len(spans) and spans[pos].start < stop:
            span = spans[pos]
            begin = max(start, span.start)
            end = min(stop, span.start + span.length)
            # Bidirectional selections can occupy several disconnected visual
            # intervals. The shaped glyph runs also respect surrogate pairs.
            boxes = sorted((run.boundingRect() for run in line.glyphRuns(begin, end - begin)),
                           key=lambda rect: rect.left())
            merged = []
            for box in boxes:
                if box.width() <= 0:
                    continue
                if merged and box.left() <= merged[-1].right() + .5:
                    merged[-1] = merged[-1].united(box)
                else:
                    merged.append(box)
            for box in merged:
                yield QRectF(box.left(), line.y(), box.width(), line.height())
            pos += 1


class _Paragraph(QWidget):
    """Position and paint the very same shaped lines used to measure the block."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout = QTextLayout()
        self._width = None
        self._line_step = 20
        self._pad_x = self._pad_y = 0
        self._ink = QColor()
        self._ranges = []
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_paragraph(self, text, font, ink, leading, spans=(), style=None):
        self.setAccessibleName(text)
        # A Qt line separator forces a break within one shaped text layout.
        shaped = text.replace("\r\n", "\u200b\u2028").replace("\r", "\u2028").replace("\n", "\u2028")
        self._layout = QTextLayout(shaped, font, self)
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self._layout.setTextOption(option)
        self._layout.setCacheEnabled(True)
        self._ranges = _qt_ranges(text, spans, style) if style is not None else []
        self._layout.setFormats(self._ranges)
        self._line_step = leading * font.pixelSize()
        self._ink = QColor(ink)
        self._width = None
        self.update()

    def fit_width(self, width):
        width = max(1, width)
        if width != self._width:
            self._layout.clearLayout()
            self._layout.beginLayout()
            y = float(self._pad_y)
            bottom = y
            while True:
                line = self._layout.createLine()
                if not line.isValid():
                    break
                line.setLineWidth(max(1, width - 2 * self._pad_x))
                line.setPosition(QPointF(self._pad_x, y))
                bottom = y + line.height()
                y += max(self._line_step, line.height())
            self._layout.endLayout()
            self.setFixedHeight(ceil(bottom + self._pad_y))
            self._width = width
        return self.height()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(self._ink)
        self._layout.draw(painter, QPointF())
        painter.end()


class QuoteText(_Paragraph):
    entered = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        self._pad_x, self._pad_y = 3, 4
        self._glass = self._reveal = self._entrance = self._answer = 1.
        self._floating = False
        self._wallpaper_bright = None
        self._length = self._visible_end = 0
        self._steps = []
        self._slot_ranges = []
        self._mask_spans = []
        self._typewriter = 1.
        self._text = ""

    def set_sentence(self, sentence, theme, sizes, floating, *, text=None, template=True):
        self._theme = theme
        self._floating = floating
        self._accent = QColor(theme.highlight)
        self._floating_accent = QColor.fromHslF(
            max(0., self._accent.hslHueF()), max(.55, self._accent.hslSaturationF()),
            max(.86, self._accent.lightnessF()))
        if sentence is None:
            text = "暂无符合条件的句子。请在托盘菜单中调整筛选条件。"
            font, spans = _font(SANS, sizes[1]), []
        else:
            if text is None:
                text = sentence.template if template else sentence.en
            families = {"sakura_academy": ACADEMY, "manga_pop": COMIC,
                        "cyber_hud": MONO}.get(theme.key, SERIF)
            font = _font(families, sizes[0], QFont.Weight.Normal)
            spans = _matches(text, sentence.highlights)
        slots = [m.span() for m in re.finditer(r"\[[^\[\]\r\n]+\]", text)] if template else []
        self._mask_spans = spans
        if sentence and not spans:
            # A legacy custom example may share no fixed expression with its skeleton.
            # Pick a contiguous piece of fixed English outside its fill-in slots.
            fixed = re.sub(r"\[[^\[\]\r\n]+\]", lambda m: " " * len(m[0]), text)
            candidates = list(re.finditer(r"[A-Za-z]+(?:[’'-][A-Za-z]+)*(?: [A-Za-z]+){0,3}", fixed))
            if candidates:
                self._mask_spans = [max(candidates, key=lambda m: len(m[0])).span()]
        self._text = text
        self._conceal_ranges = _qt_ranges(text, self._mask_spans, QTextCharFormat())
        self._length = _utf16_length(text)
        self._steps = _word_ends(text)
        strong = QTextCharFormat()
        strong.setFontWeight(QFont.Weight.DemiBold)
        self.set_paragraph(text, font, theme.text, 1.43, spans, strong)
        slot = QTextCharFormat()
        slot.setFontFamilies(SANS)
        slot.setFontWeight(QFont.Weight.Normal)
        slot.setProperty(QTextCharFormat.Property.FontPixelSize, sizes[0] - 3)
        self._slot_ranges = _qt_ranges(text, slots, slot)
        self._layout.setFormats([*self._ranges, *self._slot_ranges])
        self.set_answer_progress(self._answer)
        self.set_typewriter_progress(self._typewriter)

    def enterEvent(self, event):
        self.entered.emit()
        super().enterEvent(event)

    def set_typewriter_progress(self, value):
        self._typewriter = max(0., min(1., value))
        count = int(len(self._steps) * self._typewriter)
        self._visible_end = self._steps[count - 1] if count else 0
        if self._typewriter == 1.:
            self._visible_end = self._length
        self.update()

    def set_glass_progress(self, value):
        self._glass = max(0., min(1., value))
        self.update()

    def set_wallpaper_bright(self, bright):
        self._wallpaper_bright = bright
        self.update()

    def set_reveal(self, value):
        self._reveal = max(0., min(1., value))
        self.update()

    def set_entrance(self, value):
        self._entrance = max(0., min(1., value))
        self.update()

    def set_answer_progress(self, value):
        self._answer = max(0., min(1., value))
        text = self._text
        if self._answer != 1.:
            for start, end in reversed(self._mask_spans):
                text = text[:start] + "〔…〕" + text[end:]
        self.setAccessibleName(text)
        self.update()

    def _draw_text(self, painter, alpha, glass, *, conceal=False):
        face = "#212C3D" if self._wallpaper_bright else "#FAFAFC"
        floating_accent = self._floating_accent
        if self._wallpaper_bright:
            floating_accent = QColor.fromHslF(max(0., self._accent.hslHueF()),
                                              max(.42, self._accent.hslSaturationF()), .285)
        hidden = []
        if self._visible_end < self._length:
            clear = QTextCharFormat()
            clear.setForeground(QColor(Qt.GlobalColor.transparent))
            hidden.append(_format_range(self._visible_end, self._length - self._visible_end, clear))
        if conceal:
            clear = QTextCharFormat()
            clear.setForeground(QColor(Qt.GlobalColor.transparent))
            clear.setTextOutline(QPen(Qt.PenStyle.NoPen))
            hidden.extend(_format_range(r.start, r.length, clear) for r in self._conceal_ranges)
        if glass < 1.:
            # Slot labels already sit on opaque chips. A wallpaper halo under
            # their smaller glyphs would leave a second outline on the chip.
            painter.save()
            if self._slot_ranges:
                paper = QPainterPath()
                for box in _span_rects(self._layout, self._slot_ranges, self._visible_end):
                    paper.addRect(box.adjusted(-1.2, -.6, 1.2, .8))
                page = QPainterPath()
                page.addRect(QRectF(self.rect()).adjusted(-2, -7, 2, 2))
                painter.setClipPath(page.subtracted(paper), Qt.ClipOperation.IntersectClip)
            halo = QTextCharFormat()
            bright = self._wallpaper_bright
            shadow = QColor(255, 255, 255, 125) if bright else QColor(12, 16, 24, 190)
            halo.setForeground(shadow)
            outline = QPen(shadow, 1.35 if bright is None else .7)
            outline.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            halo.setTextOutline(outline)
            painter.setOpacity(alpha * (1 - glass))
            self._layout.draw(painter, QPointF(0, .45), [_format_range(0, self._visible_end, halo), *hidden])
            painter.restore()
        mark, slot = QTextCharFormat(), QTextCharFormat()
        accent = _mix(floating_accent, self._accent, glass)
        mark.setForeground(accent)
        # Some Windows faces resolve both requested weights to the regular face.
        # Thicken only the highlighted glyph contours in that case as well.
        mark.setTextOutline(QPen(accent, .35, Qt.PenStyle.SolidLine,
                                 Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        slot.setForeground(QColor(self._theme.slot))
        ranges = [_format_range(r.start, min(r.length, self._visible_end - r.start), style)
                  for group, style in ((self._ranges, mark), (self._slot_ranges, slot))
                  for r in group if r.start < self._visible_end]
        painter.setOpacity(alpha)
        painter.setPen(_mix(face, self._ink, glass))
        self._layout.draw(painter, QPointF(), [*ranges, *hidden])

    def paintEvent(self, event):
        alpha = self._entrance * self._reveal
        if not self._visible_end or alpha <= 0:
            return
        theme = self._theme
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        painter.translate(0, (1 - self._entrance) * 6)
        glass = self._glass if self._floating else 1.
        rects = list(_span_rects(self._layout, self._ranges, self._visible_end))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.marker))
        painter.setOpacity(alpha * self._answer * (.15 + .62 * glass))
        for rect in rects:
            y = rect.top() + rect.height() * .72
            slant = min(2.5, rect.width() / 4)
            painter.drawPolygon(QPolygonF([
                QPointF(rect.left() + slant - 1, y), QPointF(rect.right() + 1, y - .6),
                QPointF(rect.right() - slant + 1, rect.bottom()), QPointF(rect.left() - 1, rect.bottom() + .4)]))
        painter.setOpacity(alpha)
        edge = QColor(theme.slot)
        edge.setAlpha(95)
        painter.setPen(QPen(edge, .85))
        painter.setBrush(QColor(theme.chip))
        for rect in _span_rects(self._layout, self._slot_ranges, self._visible_end):
            painter.drawRoundedRect(rect.adjusted(-1, 1.5, 1, -1), 5, 5)

        # Clip the actual glyph and wallpaper-halo passes. A translucent note
        # alone would leave readable letter shapes on light and dark surfaces.
        if self._answer < 1. and self._conceal_ranges:
            rects = list(_span_rects(self._layout, self._conceal_ranges, self._visible_end))
            concealed = QPainterPath()
            concealed.setFillRule(Qt.FillRule.WindingFill)
            for rect in rects:
                concealed.addRect(rect.adjusted(-1.1, -.2, 1.1, .8))
            outside = QPainterPath()
            outside.addRect(QRectF(self.rect()).adjusted(-2, -7, 2, 1))
            painter.save()
            painter.setClipPath(outside.subtracted(concealed))
            self._draw_text(painter, alpha, glass, conceal=True)
            painter.restore()
            if self._answer > 0.:
                painter.save()
                painter.setClipPath(concealed)
                self._draw_text(painter, alpha * self._answer, glass)
                painter.restore()
            painter.setOpacity(alpha * (1 - self._answer))
            for rect in rects:
                note = rect.adjusted(.5, 2, -.5, -1)
                painter.setPen(QPen(QColor(theme.accent), .9, Qt.PenStyle.DashLine))
                painter.setBrush(QColor(theme.tint))
                painter.drawRoundedRect(note, 4, 4)
                if note.width() >= 13:
                    center = note.center()
                    painter.setPen(QPen(QColor(theme.accent), 1.2, Qt.PenStyle.SolidLine,
                                        Qt.PenCapStyle.RoundCap))
                    for dx in (-3, 0, 3):
                        painter.drawPoint(center + QPointF(dx, 0))
        else:
            self._draw_text(painter, alpha, glass)
        painter.end()


class _Chip(_Paragraph):
    def __init__(self, text, theme, pixels, parent):
        super().__init__(parent)
        self._pad_x, self._pad_y = 8, 3
        font = _font(SANS, pixels)
        self.set_paragraph(text, font, theme.muted, 1.25)
        metrics = QFontMetricsF(font, self)
        self.natural_width = ceil(max(metrics.horizontalAdvance(s) for s in text.split("\n"))) + 16
        self._fill = QColor(theme.chip)
        self.setAccessibleDescription("适用话题")

    def measured_size(self, width):
        width = max(1, min(width, self.natural_width))
        return QSize(width, self.fit_width(width))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._fill)
        radius = min(10, self.height() / 2)
        painter.drawRoundedRect(QRectF(self.rect()), radius, radius)
        painter.setPen(self._ink)
        self._layout.draw(painter, QPointF())
        painter.end()


class FlowLayout(QLayout):
    """Pack native chips into rows, wrapping text inside oversized chips."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setContentsMargins(0, 0, 0, 0)
        self._items = []

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._arrange(QRect(0, 0, width, 0), False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._arrange(rect, True)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        return QSize(1, 1)

    def _arrange(self, rect, place):
        x, y, row_height = 0, 0, 0
        for item in self._items:
            size = item.widget().measured_size(rect.width())
            if x and x + size.width() > rect.width():
                x = 0
                y += row_height + 5
                row_height = 0
            if place:
                item.setGeometry(QRect(rect.x() + x, rect.y() + y, size.width(), size.height()))
            row_height = max(row_height, size.height())
            x += size.width() + 6
        return y + row_height


class _Spark(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.color = QColor()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(self.color, 1.2, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        path = QPainterPath(QPointF(6.5, 1.2))
        for x, y in [(7.9, 5.1), (11.8, 6.5), (7.9, 7.9), (6.5, 11.8),
                     (5.1, 7.9), (1.2, 6.5), (5.1, 5.1)]:
            path.lineTo(x, y)
        path.closeSubpath()
        painter.drawPath(path)
        painter.end()


class DetailsPanel(QWidget):
    next_requested = Signal()
    copy_requested = Signal(bool)
    recall_requested = Signal(bool)
    favorite_requested = Signal()
    mastered_requested = Signal()
    speech_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.translation = _Paragraph(self)
        self.translation.setAccessibleDescription("中文对照")
        self.tip_heading = QWidget(self)
        self.spark = _Spark(self.tip_heading)
        self.tip_label = QLabel("考场用法", self.tip_heading)
        self.tip_label.setObjectName("heading")
        self.tip = _Paragraph(self)
        self.tip.setAccessibleDescription("考场用法")
        self.topics = QWidget(self)
        self.flow = FlowLayout(self.topics)
        self.score = QLabel(self)
        self.score.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.dock = QWidget(self)
        self.buttons = [QPushButton(self.dock) for _ in range(5)]
        self.buttons[0].setObjectName("next")
        self.buttons[0].setText("换一句")
        self.speaker = QToolButton(self.dock)
        self.speaker.setObjectName("headerAction")
        self.speaker.setCheckable(True)
        self._speaking = False
        self.speaker.clicked.connect(self._request_speech)
        for button in [*self.buttons, self.speaker]:
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.setIconSize(QSize(15, 15))
        for index in (1, 3, 4):
            self.buttons[index].setCheckable(True)
        self.buttons[0].clicked.connect(self.next_requested.emit)
        self.buttons[1].clicked.connect(lambda checked: self.recall_requested.emit(checked))
        self.buttons[2].clicked.connect(lambda: self.copy_requested.emit(False))
        self.buttons[3].clicked.connect(self.favorite_requested.emit)
        self.buttons[4].clicked.connect(self.mastered_requested.emit)
        self.copy_full_action = QAction("复制全套", self.buttons[2])
        self.copy_full_action.triggered.connect(lambda: self.copy_requested.emit(True))
        self.buttons[2].setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.buttons[2].addAction(self.copy_full_action)
        self._active = False
        self._width = None

    def _request_speech(self):
        # The service confirms the checked state after accepting the request.
        self.speaker.setChecked(self._speaking)
        self.speech_requested.emit()

    def set_speaking(self, speaking):
        self._speaking = bool(speaking)
        self.speaker.setChecked(self._speaking)
        if self._speaking:
            label = "停止朗读"
        else:
            label = "朗读第一条英文范例" if self._template else "朗读当前英文范例"
        self.speaker.setAccessibleName(label)
        self.speaker.setToolTip(label)
        self.speaker.setIcon(line_icon("stop" if speaking else "speaker",
                                       self._theme.accent if speaking else self._theme.muted, 15))

    def set_sentence(self, sentence, theme, sizes, favorite, mastered, *, translation=None,
                     recall=False, template=True):
        self._active = sentence is not None
        self._width = None
        self._theme = theme
        self._template = template
        self.set_speaking(self._speaking)
        self.speaker.setEnabled(bool(sentence and sentence.examples))
        while self.flow.count():
            chip = self.flow.takeAt(0).widget()
            chip.hide()
            chip.deleteLater()
        if sentence is None:
            return
        self.translation.set_paragraph(translation or sentence.zh, _font(SANS, sizes[1]),
                                       _mix(theme.text, theme.muted, .46), 1.4)
        self.tip_label.setFont(_font(SANS, sizes[2], QFont.Weight.DemiBold))
        self.tip_label.setStyleSheet(f"color: {theme.accent}; background: transparent")
        self.spark.color = QColor(theme.accent)
        self.tip.set_paragraph(sentence.tip, _font(SANS, sizes[1] - 1), theme.muted, 1.4)
        for topic in sentence.topics:
            chip = _Chip(topic, theme, max(10, sizes[2] - 1), self.topics)
            self.flow.addWidget(chip)
            chip.show()
        stars = max(0, min(5, sentence.score))
        self.score.setText("考场推荐  " + "★" * stars + "☆" * (5 - stars))
        self.score.setFont(_font(SANS, sizes[2]))
        self.score.setStyleSheet(f"color: {theme.accent}; background: transparent")
        self.score.setAccessibleName(f"考场推荐 {stars} 星")
        self.score.setToolTip(self.score.accessibleName())
        self.buttons[1].setChecked(recall)
        self.buttons[3].setChecked(favorite)
        self.buttons[4].setChecked(mastered)
        captions = ["换一句", "抽背模式", "复制模板" if template else "复制范例",
                    "取消收藏" if favorite else "收藏", "取消已掌握标记" if mastered else "标记为已掌握"]
        names = ["refresh", "eye_off" if recall else "eye", "copy",
                 "star_filled" if favorite else "star", "check"]
        tips = ["换到下一条句式", "关闭抽背，显示加分短语" if recall else "开启抽背，遮住加分短语",
                f"单击{captions[2]}；右键选择「复制全套」", captions[3] + "这条句式",
                "取消这条句式的已掌握标记" if mastered else "将这条句式标记为已掌握"]
        for index, (button, caption, name) in enumerate(zip(self.buttons, captions, names)):
            button.setAccessibleName(caption)
            button.setToolTip(tips[index])
            color = theme.accent if index == 0 or button.isChecked() else theme.muted
            button.setIcon(line_icon(name, color, size=15))
        self.update()

    def fit_width(self, width):
        width = max(1, width)
        if width == self._width:
            return self.height()
        self._width = width
        if not self._active:
            self.setFixedHeight(0)
            return 0
        height = self.translation.fit_width(width)
        self.translation.setGeometry(0, 0, width, height)
        y = height + 9
        inset = min(12, width // 6)
        label_height = self.tip_label.sizeHint().height()
        self.tip_heading.setGeometry(inset, y + 6, width - 2 * inset, label_height)
        self.spark.setGeometry(0, (label_height - 13) // 2, 13, 13)
        self.tip_label.setGeometry(17, 0, max(1, width - 2 * inset - 17), label_height)
        tip_width = max(1, width - 2 * inset)
        height = self.tip.fit_width(tip_width)
        self.tip.setGeometry(inset, y + 7 + label_height, tip_width, height)
        self._callout = QRectF(0, y, width, height + label_height + 14)
        y = round(self._callout.bottom()) + 8
        score_width = self.score.sizeHint().width() + 1
        together = width >= score_width + 105
        topic_width = max(1, width - score_width - 9) if together else width
        height = self.flow.heightForWidth(topic_width)
        self.topics.setGeometry(0, y, topic_width, height)
        self.flow.setGeometry(self.topics.rect())
        score_y = y if together else y + height + 3
        self.score.setGeometry(max(0, width - score_width), score_y, min(score_width, width), 22)
        y = max(y + height, score_y + 22) + 10
        dock_height = self._place_actions(width)
        self.dock.setGeometry(0, y, width, dock_height)
        self.setFixedHeight(y + dock_height)
        return self.height()

    def _place_actions(self, width):
        side, gap = 30, 4
        actions = [self.speaker, *self.buttons[1:]]
        count = len(actions)
        total = count * side + (count - 1) * gap + 10
        next_width = min(width, max(88, self.buttons[0].sizeHint().width() + 19))
        same_row = width >= next_width + total + 10
        left = (width - next_width - total - 10) // 2 if same_row else (width - next_width) // 2
        self.buttons[0].setGeometry(left, 0, next_width, 34)
        columns = max(1, min(count, (width - 10 + gap) // (side + gap)))
        group_width = min(width, columns * (side + gap) - gap + 10)
        group_x = left + next_width + 10 if same_row else (width - group_width) // 2
        group_y = 0 if same_row else 38
        self._group = QRectF(group_x, group_y, group_width, (ceil(count / columns) - 1) * (side + gap) + side + 6)
        for i, button in enumerate(actions):
            row, col = divmod(i, columns)
            button.setGeometry(group_x + 5 + col * (side + gap), group_y + 3 + row * (side + gap),
                               max(1, min(side, width - 10)), side)
        return round(self._group.bottom())

    def paintEvent(self, event):
        if not self._active or self._width is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self._theme.callout))
        p.drawRoundedRect(self._callout, 8, 8)
        p.setBrush(QColor(self._theme.accent))
        p.drawRoundedRect(self._callout.adjusted(0, 6, 3 - self._callout.width(), -6), 1.5, 1.5)
        group = self._group.translated(self.dock.x(), self.dock.y()).adjusted(.5, .5, -.5, -.5)
        p.setBrush(QColor(self._theme.chip))
        p.setPen(QPen(QColor(self._theme.rule), .8))
        p.drawRoundedRect(group, 16, 16)
        p.end()
