"""Connect the card, local study history, calendar and system tray."""

import sys
from datetime import date, datetime, time, timedelta

from PySide6.QtCore import QDate, QObject, QPointF, QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QAction, QActionGroup, QColor, QCursor, QDesktopServices, QIcon, QKeySequence, QLinearGradient,
    QPainter, QPen, QPixmap, QPolygonF,
)
from PySide6.QtWidgets import (
    QApplication, QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QMenu,
    QMessageBox, QSystemTrayIcon,
)

from . import autostart
from .browser import PatternBrowser
from .config import BUILTIN_MASCOTS, DAILY_GOAL, load_config, save_config
from .data_loader import CATEGORIES, load_sentences, select_daily, select_next
from .paths import user_data_dir, user_mascots_dir
from .themes import THEMES, menu_stylesheet
from .tts import SpeechReader
from .widget import CardWidget


def make_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64, 128):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(size / 64, size / 64)
        enamel = QLinearGradient(0, 0, 58, 64)
        enamel.setColorAt(0, QColor("#41476E"))
        enamel.setColorAt(1, QColor("#25263F"))
        painter.setBrush(enamel)
        painter.setPen(QPen(QColor("#9BA5C7"), 2))
        painter.drawRoundedRect(QRectF(2, 2, 60, 60), 16, 16)
        pen = QPen(QColor("#FFF3DF"), 6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(QRectF(14, 17, 31, 32), 48 * 16, 270 * 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#FFC96F"))
        painter.drawPolygon(QPolygonF([QPointF(47, 9), QPointF(49.3, 16),
                                      QPointF(56, 18.3), QPointF(49.3, 21),
                                      QPointF(47, 28), QPointF(44.6, 21),
                                      QPointF(38, 18.3), QPointF(44.6, 16)]))
        painter.end()
        icon.addPixmap(pixmap)
    return icon


class TrayController(QObject):
    def __init__(self, app: QApplication):
        super().__init__(app)
        self.app = app
        self.config = load_config()
        self.day = date.today()
        self.sentences, warnings = load_sentences()
        self.current = None
        self.browser: PatternBrowser | None = None
        self.card = CardWidget(self.config)
        self.card.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.speech = SpeechReader(self)
        self.speech.speaking_changed.connect(self.card.set_speaking)
        self.speech.failed.connect(self._notify)
        self.card.speech_requested.connect(self.toggle_speech)
        self.card.speech_cancel_requested.connect(self.speech.stop)
        app.aboutToQuit.connect(self.speech.shutdown)
        self.card.next_requested.connect(self.next_sentence)
        self.card.favorite_requested.connect(self.toggle_favorite)
        self.card.mastered_requested.connect(self.toggle_mastered)
        self.card.study_completed.connect(self._record_recall)
        self.card.pin_requested.connect(self.toggle_pinned)
        self.card.mascot_file_changed.connect(self._remember_mascot)
        self.card.position_saved.connect(self._save_position)

        icon = make_icon()
        app.setWindowIcon(icon)
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("CET-Corner · 四六级桌角金句")
        self.menu = QMenu()
        self.choices = {}
        self._build_menu()
        for popup in (self.menu, *self.menu.findChildren(QMenu)):
            popup.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
            popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._apply_menu_theme()
        # A native Windows tray menu bypasses QWidget painting. On Windows
        # open the same styled popup used by the card when Context is emitted.
        if sys.platform != "win32":
            self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._activated)
        self.card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.card.customContextMenuRequested.connect(
            lambda point: self.menu.popup(self.card.mapToGlobal(point)))
        self.clock = QTimer(self)
        self.clock.setSingleShot(True)
        self.clock.setTimerType(Qt.TimerType.PreciseTimer)
        self.clock.timeout.connect(self._check_day)
        app.applicationStateChanged.connect(self._check_day)
        app.aboutToQuit.connect(self.tray.hide)
        self.tray.show()

        notice = self._present(self._daily_selection())
        self.card.restore_position()
        self.card.show()
        if warnings or notice:
            self._notify(" ".join(filter(None, [*warnings, notice])))
        self._check_day()

    def _group(self, parent, title, field, entries=()):
        menu = parent.addMenu(title)
        group = QActionGroup(menu)
        group.triggered.connect(lambda action: self._set_preference(field, action.data()))
        self.choices[field] = (menu, group)
        self._fill_group(field, entries)

    def _fill_group(self, field, entries):
        menu, group = self.choices[field]
        for action in menu.actions():
            group.removeAction(action)
            menu.removeAction(action)
            action.deleteLater()
        current = self.config.theme_key if field == "theme" else getattr(self.config, field)
        for value, label in entries:
            action = menu.addAction(label.replace("&", "&&"))
            action.setData(value)
            action.setCheckable(True)
            group.addAction(action)
            action.setChecked(value == current)

    def _refresh_filter_choices(self):
        levels = {"CET4": "仅四级（CET4）", "CET6": "仅六级（CET6）"}
        categories = dict.fromkeys(CATEGORIES)
        for sentence in self.sentences:
            levels.setdefault(sentence.level, sentence.level)
            categories.setdefault(sentence.category)
        if self.config.level:
            levels.setdefault(self.config.level, self.config.level)
        if self.config.category:
            categories.setdefault(self.config.category)
        self._fill_group("level", [(None, "全部等级"), *levels.items()])
        category_options = [(name, name) for name in categories]
        self._fill_group("category", [(None, "全部分类"), *category_options])

    @staticmethod
    def _toggle(menu, title, callback):
        action = QAction(title, menu)
        action.setCheckable(True)
        action.triggered.connect(callback)
        menu.addAction(action)
        return action

    def _build_menu(self):
        self.visibility_action = self.menu.addAction("隐藏卡片", self.toggle_visibility)
        self.menu.addAction("换一句", self.next_sentence)
        # The card and tray share this menu; the same action also owns the
        # shortcut while the card or one of its controls has keyboard focus.
        browse = QAction("浏览全部句式 / 考前速查…", self.card)
        browse.setShortcut(QKeySequence("Ctrl+F"))
        browse.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        browse.triggered.connect(self.open_browser)
        self.card.addAction(browse)
        self.menu.addAction(browse)
        self.menu.addSeparator()
        filters = self.menu.addMenu("筛选")
        self._group(filters, "等级", "level")
        self._group(filters, "写作分类", "category")
        self._refresh_filter_choices()
        self.favorites_action = self._toggle(
            filters, "仅看收藏集", lambda checked: self._set_preference("favorites_only", checked))
        looks = self.menu.addMenu("外观")
        self._group(looks, "显示风格", "surface_style",
                    [("floating", "壁纸浮字 · Floating Ink"), ("card", "常驻对话框")])
        self._group(looks, "主题", "theme", [(key, theme.name) for key, theme in THEMES.items()])
        self._group(looks, "透明度", "opacity", [(n, f"{n}%") for n in (60, 75, 90, 100)])
        self._group(looks, "字号", "font_size", [("small", "小"), ("medium", "中"), ("large", "大")])
        companion = self.menu.addMenu("陪读与动效")
        self.mascot_action = self._toggle(
            companion, "显示看板娘", lambda checked: self._set_preference("show_mascot", checked))
        self._group(companion, "选择陪读角色", "mascot_file",
                    [(None, "自动 / 用户素材"), (":builtin:page", "陪读 A"), (":builtin:inkdrop", "陪读 B")])
        companion.addAction("打开看板娘素材目录", lambda: self._open_folder(user_mascots_dir()))
        companion.addAction("重新读取目录角色", self.reload_directory_mascot)
        companion.addSeparator()
        self.typing_action = self._toggle(
            companion, "打字机效果", lambda checked: self._set_preference("typewriter_enabled", checked))
        self.particles_action = self._toggle(
            companion, "氛围动效", lambda checked: self._set_preference("particles_enabled", checked))
        window = self.menu.addMenu("窗口设置")
        self._group(window, "显示模式", "window_mode", [("desktop", "贴在桌面"), ("top", "置顶悬浮")])
        self.lock_action = self._toggle(
            window, "锁定位置（防误拖）", lambda checked: self._set_preference("locked", checked))
        window.addAction("重置到右上角", self.card.reset_position)
        window.addSeparator()
        self.countdown_action = self._toggle(window, "显示考试倒计时", self._toggle_countdown)
        window.addAction("设置考试日期…", self.set_exam_date)
        system = self.menu.addMenu("数据与系统")
        system.addAction("打开用户数据目录", self.open_data_folder)
        system.addAction("重新加载句库", self.reload_library)
        self.clear_action = system.addAction("重置已掌握记录…", self.reset_mastered)
        system.addSeparator()
        self.startup_action = self._toggle(system, "开机自启", self._toggle_autostart)
        self.menu.addSeparator()
        self.menu.addAction("退出 CET-Corner", self.app.quit)
        self.menu.aboutToShow.connect(self._sync_menu)
        self._sync_menu()

    def _sync_menu(self):
        self.visibility_action.setText("隐藏卡片" if self.card.isVisible() else "显示卡片")
        self.favorites_action.setChecked(self.config.favorites_only)
        self.lock_action.setChecked(self.config.locked)
        self.countdown_action.setChecked(self.config.show_countdown)
        self.mascot_action.setChecked(self.config.show_mascot)
        self.typing_action.setChecked(self.config.typewriter_enabled)
        self.particles_action.setChecked(self.config.particles_enabled)
        self.clear_action.setEnabled(bool(self.config.mastered))
        for field, (_, group) in self.choices.items():
            current = self.config.theme_key if field == "theme" else getattr(self.config, field)
            if field == "mascot_file" and current not in BUILTIN_MASCOTS:
                current = None
            for action in group.actions():
                action.setChecked(action.data() == current)
        self.startup_action.setEnabled(sys.platform == "win32")
        try:
            self.startup_action.setChecked(autostart.is_enabled())
        except OSError:
            self.startup_action.setEnabled(False)

    def _notify(self, text):
        if self.card.isVisible() or not self.tray.supportsMessages():
            self.card.notify(text, 3200)
        else:
            self.tray.showMessage("CET-Corner", text, QSystemTrayIcon.MessageIcon.Information, 3200)

    def _save(self):
        try:
            save_config(self.config)
        except OSError as exc:
            self._notify(f"设置未能写入用户目录。{exc}")

    def _save_position(self, x, y):
        self.config.position = (x, y)
        self._save()

    def _remember_mascot(self, filename):
        self.config.mascot_file = filename
        self._save()

    def reload_directory_mascot(self):
        self.config.mascot_file = None
        self.card.reload_mascot()
        self._save()
        self._notify("已重新读取陪读角色")

    def _daily_selection(self):
        return select_daily(self.sentences, self.config, self.day.isoformat())

    def _present(self, selection, *, new_day=False):
        self.current, notice = selection
        if self.current:
            sentence_id = self.current.id
            if sentence_id in self.config.recent:
                self.config.recent.remove(sentence_id)
            self.config.recent.append(sentence_id)
        self.card.set_sentence(self.current, new_day=new_day)
        self._save()
        return notice

    def _pick(self, selection, *, new_day=False):
        notice = self._present(selection, new_day=new_day)
        if notice:
            self._notify(notice)

    def _apply_menu_theme(self):
        theme = THEMES[self.config.theme_key]
        self.menu.setStyleSheet(menu_stylesheet(theme))
        if self.browser is not None:
            self.browser.set_theme(theme)

    def _set_preference(self, field, value):
        setattr(self.config, field, value)
        if field in ("level", "category", "favorites_only"):
            self._pick(self._daily_selection())
        else:
            self.card.apply_settings()
            if field == "theme":
                self._apply_menu_theme()
            elif field == "window_mode" and self.browser is not None:
                self.browser.set_pinned(value == "top")
            self._save()
            if field == "mascot_file" and value in BUILTIN_MASCOTS and not self.card._mascot._poses:
                self._notify("该内置角色的素材不可用，请检查安装文件。")

    def toggle_pinned(self):
        mode = "desktop" if self.config.window_mode == "top" else "top"
        self._set_preference("window_mode", mode)

    def _activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_visibility()
        elif reason == QSystemTrayIcon.ActivationReason.Context and sys.platform == "win32":
            self.menu.popup(QCursor.pos())

    def show_card(self):
        self.card.showNormal()
        self.card.raise_()
        self.card.activateWindow()

    def toggle_visibility(self):
        if self.card.isVisible():
            self.card.hide()
        else:
            self.show_card()

    def next_sentence(self):
        current_id = self.current.id if self.current else None
        self._pick(select_next(self.sentences, self.config, current_id))

    def toggle_speech(self):
        if self.speech.is_speaking:
            self.speech.stop()
        else:
            text = self.card.spoken_example()
            if text:
                self.speech.speak(text)

    def open_browser(self):
        if self.browser is None:
            self.browser = PatternBrowser()
            self.browser.setWindowIcon(self.app.windowIcon())
            self.browser.set_theme(THEMES[self.config.theme_key])
            self.browser.set_library(self.sentences, self.config.favorites)
            self.browser.pattern_selected.connect(self._show_browsed_pattern)
            self.destroyed.connect(self.browser.deleteLater)
        screen = self.card.screen() if self.card.isVisible() else self.app.screenAt(QCursor.pos())
        self.browser.present(screen or self.app.primaryScreen(), pinned=self.config.window_mode == "top")

    def _show_browsed_pattern(self, sentence_id):
        chosen = next((s for s in self.sentences if s.id == sentence_id), None)
        if chosen is None:
            return
        self.browser.hide()
        self._present((chosen, ""))
        self.show_card()
        self.card.setFocus(Qt.FocusReason.OtherFocusReason)

    def toggle_favorite(self):
        if not self.current:
            return
        sentence_id = self.current.id
        removing = sentence_id in self.config.favorites
        if removing:
            self.config.favorites.remove(sentence_id)
        else:
            self.config.favorites.append(sentence_id)
            self.card.celebrate("favorite")
        if self.browser is not None:
            self.browser.set_favorites(self.config.favorites)
        if removing and self.config.favorites_only:
            self._pick(self._daily_selection())
            return
        self.card.set_sentence(self.current)
        self._save()

    def toggle_mastered(self):
        if not self.current:
            return
        sentence_id = self.current.id
        if sentence_id in self.config.mastered:
            self.config.mastered.remove(sentence_id)
            self.card.set_sentence(self.current)
            self._save()
        else:
            self.config.mastered.append(sentence_id)
            self.card.set_sentence(self.current)
            self._record_credit(sentence_id, mastered=True)

    def _record_credit(self, sentence_id, *, mastered=False):
        today = date.today()
        added = self.config.record_study(sentence_id, today)
        if added:
            self.card.refresh_study_progress()
        if added or mastered:
            self._save()
        if added and len(self.config.study_log[today.isoformat()]) == DAILY_GOAL:
            self.card.celebrate("goal")
        elif mastered:
            self.card.celebrate("mastered")

    def _record_recall(self, sentence_id):
        if self.current and self.current.id == sentence_id:
            self._record_credit(sentence_id)

    def _check_day(self, *_):
        now = datetime.now()
        if now.date() != self.day:
            self.day = now.date()
            self._pick(self._daily_selection(), new_day=True)
        midnight = datetime.combine(now.date() + timedelta(days=1), time.min)
        # The minute cap also picks up a clock change or wake from sleep.
        self.clock.start(max(1, min(60_000, int((midnight - now).total_seconds() * 1000) + 1)))

    def _toggle_countdown(self, checked):
        if checked and not self.config.exam_date:
            self.set_exam_date()
            self.countdown_action.setChecked(self.config.show_countdown)
            return
        self._set_preference("show_countdown", checked)

    def set_exam_date(self):
        dialog = QDialog()
        dialog.setWindowTitle("设置四六级考试日期")
        layout = QFormLayout(dialog)
        calendar = QDateEdit(dialog)
        calendar.setCalendarPopup(True)
        calendar.setDisplayFormat("yyyy-MM-dd")
        initial = QDate.fromString(self.config.exam_date or "", Qt.DateFormat.ISODate)
        calendar.setDate(initial if initial.isValid() else QDate.currentDate())
        layout.addRow("考试日期", calendar)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("保存")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.config.exam_date = calendar.date().toString(Qt.DateFormat.ISODate)
            self._set_preference("show_countdown", True)

    def reload_library(self):
        self.sentences, warnings = load_sentences()
        self._refresh_filter_choices()
        if self.browser is not None:
            self.browser.set_library(self.sentences, self.config.favorites)
        notice = self._present(self._daily_selection())
        notes = [*warnings, notice]
        self._notify(" ".join(filter(None, notes)) or f"已载入 {len(self.sentences)} 条金句")

    def open_data_folder(self):
        self._open_folder(user_data_dir())

    def _open_folder(self, path):
        try:
            path.mkdir(parents=True, exist_ok=True)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                self._notify(f"请在资源管理器中打开 {path}")
        except OSError as exc:
            self._notify(f"无法打开用户目录。{exc}")

    def reset_mastered(self):
        if not self.config.mastered:
            return
        box = QMessageBox()
        box.setWindowTitle("重置已掌握记录")
        box.setText(f"将 {len(self.config.mastered)} 条已掌握记录清空，重新开始练习？")
        reset = box.addButton("清空记录", QMessageBox.ButtonRole.DestructiveRole)
        cancel = box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel)
        box.exec()
        if box.clickedButton() is reset:
            self.config.mastered.clear()
            self.card.set_sentence(self.current)
            self._save()
            self._notify("已清空掌握记录")

    def _toggle_autostart(self, checked):
        try:
            autostart.set_enabled(checked)
        except OSError as exc:
            self._notify(f"开机自启设置失败。{exc}")
        self._sync_menu()
