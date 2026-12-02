"""Modeless quick reference for the local writing-pattern library."""

from html import escape
import re
import unicodedata

from PySide6.QtCore import QEvent, QPointF, QSignalBlocker, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QTextDocument
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListView, QListWidget, QListWidgetItem, QSizePolicy, QStyle,
    QStyledItemDelegate, QToolButton, QVBoxLayout,
)

from .categories import CATEGORIES, LEVEL_QUOTAS
from .themes import THEMES, Theme


def _normalize(text):
    return unicodedata.normalize("NFKC", text).casefold()


class PatternIndex:
    def __init__(self, sentences):
        self.entries = []
        for sentence in sentences:
            fields = [sentence.pattern_name, sentence.template, sentence.template_zh,
                      sentence.en, sentence.zh, sentence.tip, sentence.level, sentence.category,
                      *sentence.topics]
            for example in sentence.examples:
                fields.extend((example.topic, example.en, example.zh))
            self.entries.append((sentence, _normalize("\n".join(fields))))

    def find(self, query, level=None, category=None, favorites=None):
        terms = _normalize(query).split()
        return [s for s, text in self.entries
                if (level is None or s.level == level)
                and (category is None or s.category == category)
                and (favorites is None or s.id in favorites)
                and all(term in text for term in terms)]


class _PatternDelegate(QStyledItemDelegate):
    """Share each row's text layout between measurement and painting."""

    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.width = 0
        self.documents = {}
        self.theme = THEMES["sakura_academy"]

    def _document(self, index):
        width = max(1, self.view.viewport().width() - 30)
        if self.width != width:
            self.width = width
            self.documents.clear()
        sentence = index.data(Qt.ItemDataRole.UserRole)
        key = (sentence.pattern_name, sentence.level, sentence.category, sentence.template)
        if key not in self.documents:
            t = self.theme
            doc = QTextDocument()
            doc.setDocumentMargin(0)
            doc.setDefaultFont(self.view.font())
            name = escape(sentence.pattern_name)
            level = escape(sentence.level)
            category = escape(sentence.category)
            skeleton = re.sub(r"\[[^\[\]\r\n]+\]", lambda m: f'<span style="color:{t.slot}">{m[0]}</span>',
                              escape(sentence.template)).replace("\n", "<br>")
            doc.setHtml(
                f'<div style="font-size:15px;font-weight:600;color:{t.text}">{name}'
                f'&nbsp;&nbsp;<span style="font-size:11px;color:{t.accent}">{level}</span>'
                f'&nbsp;<span style="font-size:11px;font-weight:400;color:{t.muted}">· {category}</span></div>'
                f'<p style="margin:4px 0 0;font-size:14px;color:{t.text}">{skeleton}</p>'
            )
            doc.setTextWidth(width)
            self.documents[key] = doc
        return self.documents[key]

    def sizeHint(self, option, index):
        return QSize(self.view.viewport().width(), self._document(index).size().toSize().height() + 20)

    def paint(self, painter, option, index):
        t = self.theme
        rect = option.rect
        selected = option.state & QStyle.StateFlag.State_Selected
        hovered = option.state & QStyle.StateFlag.State_MouseOver
        painter.save()
        painter.setClipRect(rect)
        painter.fillRect(rect, QColor(t.tint if selected else t.callout if hovered else t.menu))
        painter.fillRect(rect.left(), rect.bottom(), rect.width(), 1, QColor(t.rule))
        if selected:
            painter.fillRect(rect.left(), rect.top() + 5, 3, rect.height() - 10, QColor(t.accent))
        painter.translate(rect.left() + 15, rect.top() + 9)
        self._document(index).drawContents(painter)
        painter.restore()


class _FilterCombo(QComboBox):
    """Keep the native popup and paint its indicator in the current palette."""

    def paintEvent(self, event):
        super().paintEvent(event)
        x = 15 if self.layoutDirection() == Qt.LayoutDirection.RightToLeft else self.width() - 15
        y = self.height() * .5
        arrow = QPainterPath(QPointF(x - 3.5, y - 1.5))
        arrow.lineTo(x, y + 2)
        arrow.lineTo(x + 3.5, y - 1.5)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(self.palette().color(self.foregroundRole()), 1.4, Qt.PenStyle.SolidLine,
                                Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            painter.drawPath(arrow)


class PatternBrowser(QDialog):
    pattern_selected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._center_on_show = True
        self.setWindowTitle("CET-Corner · 考前速查")
        self.resize(570, 590)
        self.index = PatternIndex(())
        self._favorites = set()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 15, 18, 12)
        layout.setSpacing(9)

        banner = QFrame()
        banner.setObjectName("banner")
        heading = QHBoxLayout(banner)
        heading.setContentsMargins(13, 5, 13, 5)
        title = QLabel("考前速查")
        title.setObjectName("title")
        heading.addWidget(title)
        heading.addStretch()
        self.count = QLabel()
        self.count.setObjectName("count")
        heading.addWidget(self.count)
        layout.addWidget(banner)

        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索句式名、英文、中文或话题…")
        self.search.setAccessibleName("搜索句式")
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)

        filters = QHBoxLayout()
        filters.setSpacing(8)
        self.level = _FilterCombo()
        self.category = _FilterCombo()
        for combo, label, stretch in ((self.level, "考试等级", 2), (self.category, "写作分类", 3)):
            combo.setAccessibleName(label)
            combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            filters.addWidget(combo, stretch)
        self.favorites_only = QToolButton()
        self.favorites_only.setAccessibleName("仅看收藏")
        self.favorites_only.setCheckable(True)
        self.favorites_only.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        filters.addWidget(self.favorites_only)
        layout.addLayout(filters)

        self.results = QListWidget()
        self.results.setAccessibleName("句式列表")
        self.results.setMouseTracking(True)
        self.results.setResizeMode(QListView.ResizeMode.Adjust)
        self.results.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.results.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.results.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.delegate = _PatternDelegate(self.results)
        self.results.setItemDelegate(self.delegate)
        layout.addWidget(self.results, 1)
        self.empty = QLabel()
        self.empty.setObjectName("empty")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        layout.addWidget(self.empty, 1)
        hint = QLabel("方向键选择句式     Enter 在卡片中打开")
        hint.setObjectName("hint")
        layout.addWidget(hint)

        self.results.clicked.connect(self._open_index)
        self.search.installEventFilter(self)
        self.results.installEventFilter(self)
        self.search.textChanged.connect(self._refresh)
        self.level.currentIndexChanged.connect(self._refresh)
        self.category.currentIndexChanged.connect(self._refresh)
        self.favorites_only.toggled.connect(self._refresh)
        self.set_theme(THEMES["sakura_academy"])
        self.set_library((), ())

    def set_library(self, sentences, favorites):
        sentences = tuple(sentences)
        self.index = PatternIndex(sentences)
        self.delegate.documents.clear()
        for combo, all_label, standard, values in (
            (self.level, "全部等级", LEVEL_QUOTAS, {s.level for s in sentences}),
            (self.category, "全部分类", CATEGORIES, {s.category for s in sentences}),
        ):
            current = combo.currentData()
            with QSignalBlocker(combo):
                combo.clear()
                combo.addItem(all_label, None)
                for value in (*standard, *sorted(values.difference(standard), key=str.casefold)):
                    combo.addItem(value, value)
                combo.setCurrentIndex(max(0, combo.findData(current)))
        self.set_favorites(favorites)

    def set_favorites(self, favorites):
        self._favorites = set(favorites)
        self._refresh()

    def _refresh(self):
        checked = self.favorites_only.isChecked()
        self.favorites_only.setText("★  仅看收藏" if checked else "☆  仅看收藏")
        rows = self.index.find(self.search.text(), self.level.currentData(), self.category.currentData(),
                               self._favorites if checked else None)
        old = self.results.currentItem()
        old_id = old.data(Qt.ItemDataRole.UserRole).id if old else None
        self.results.clear()
        current = 0
        for row, s in enumerate(rows):
            item = QListWidgetItem(f"{s.pattern_name}  {s.level} · {s.category}\n{s.template}")
            item.setData(Qt.ItemDataRole.UserRole, s)
            self.results.addItem(item)
            if s.id == old_id:
                current = row
        if rows:
            self.results.setCurrentRow(current)
        total = len(self.index.entries)
        self.count.setText(f"共 {total} 个句式" if len(rows) == total else f"匹配 {len(rows)} / {total}")
        self.results.setVisible(bool(rows))
        self.empty.setVisible(not rows)
        if not self.index.entries:
            self.empty.setText("句库为空")
        elif checked:
            self.empty.setText("当前条件下没有收藏的句式")
        else:
            self.empty.setText("没有匹配的句式\n试试其他关键词或筛选条件")

    def _open_index(self, index):
        if index.isValid():
            self.pattern_selected.emit(index.data(Qt.ItemDataRole.UserRole).id)

    def focus_search(self):
        self.search.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.search.selectAll()

    def set_pinned(self, pinned):
        hint = Qt.WindowType.WindowStaysOnTopHint
        if bool(self.windowFlags() & hint) != pinned:
            visible = self.isVisible()
            self.setWindowFlag(hint, pinned)
            if visible:
                self.show()

    def present(self, screen, *, pinned):
        if screen is not None and not self.isVisible() and self.screen() != screen:
            self.setScreen(screen)
            self._center_on_show = True
        self.set_pinned(pinned)
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.focus_search()

    def showEvent(self, event):
        super().showEvent(event)
        screen = self.screen()
        if screen is None:
            return
        area = screen.availableGeometry().adjusted(6, 6, -6, -6)
        frame = self.frameGeometry()
        chrome = frame.size() - self.size()
        size = self.size().boundedTo(area.size() - chrome)
        if self.size() != size:
            self.resize(size)
        frame = self.frameGeometry()
        if self._center_on_show:
            frame.moveCenter(area.center())
            self._center_on_show = False
        x = max(area.left(), min(frame.left(), area.right() + 1 - frame.width()))
        y = max(area.top(), min(frame.top(), area.bottom() + 1 - frame.height()))
        self.move(x, y)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress and obj in (self.search, self.results):
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if not event.isAutoRepeat():
                    self._open_index(self.results.currentIndex())
                return True
            if obj is self.search and event.key() == Qt.Key.Key_Down and self.results.count():
                self.results.setFocus()
                return True
        return super().eventFilter(obj, event)

    def set_theme(self, theme: Theme):
        self.delegate.theme = theme
        self.delegate.documents.clear()
        radius = 3 if theme.key in ("manga_pop", "cyber_hud") else 7
        self.setStyleSheet(f"""
            QDialog {{ background: {theme.surface}; }}
            QWidget {{ color: {theme.text}; font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
                      font-size: 13px; }}
            QFrame#banner {{ border: 1px solid {theme.rule}; border-radius: {radius}px;
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0.4,
                    stop:0 {theme.marker}, stop:0.55 {theme.surface}, stop:0.73 {theme.surface},
                    stop:0.731 {theme.tint}, stop:0.75 {theme.tint}, stop:0.751 {theme.surface},
                    stop:0.77 {theme.surface}, stop:0.771 {theme.tint}, stop:1 {theme.marker}); }}
            QLabel#title {{ font-size: 22px; font-weight: 700; }}
            QLabel#count {{ color: {theme.accent}; background: {theme.tint}; padding: 3px 8px;
                           border-radius: {radius}px; font-weight: 600; }}
            QLabel#hint, QLabel#empty {{ color: {theme.muted}; }}
            QLineEdit, QComboBox, QToolButton, QListWidget, QLabel#empty {{
                background: {theme.menu}; border: 1px solid {theme.border}; border-radius: {radius}px; }}
            QLineEdit {{ padding: 7px 9px; font-size: 14px; selection-background-color: {theme.tint};
                         selection-color: {theme.text}; placeholder-text-color: {theme.muted}; }}
            QComboBox, QToolButton {{ padding: 5px 8px; }}
            QComboBox {{ padding-right: 25px; }}
            QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right;
                                    border: none; background: transparent; width: 25px; }}
            QComboBox::down-arrow {{ image: none; width: 0; height: 0; }}
            QToolButton:checked {{ color: {theme.accent}; background: {theme.tint}; }}
            QComboBox QAbstractItemView {{ background: {theme.menu}; color: {theme.text};
                selection-background-color: {theme.tint}; selection-color: {theme.accent}; }}
            QLineEdit:focus, QComboBox:focus, QToolButton:focus, QListWidget:focus {{
                border-color: {theme.accent}; }}
            QScrollBar:vertical {{ background: {theme.menu}; width: 9px; }}
            QScrollBar::handle:vertical {{ background: {theme.border}; min-height: 22px; border-radius: 4px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
        """)
        self.results.viewport().update()
