"""End-to-end study credit and legibility regressions."""

from datetime import date, timedelta
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QFontDatabase, QPixmap, QRegion
from PySide6.QtWidgets import QApplication, QWidget

from src.config import load_config
from src.reading import QuoteText, _span_rects
from src.themes import SIZES, THEMES
from src.tray import TrayController


class StudySessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])
        fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        for name in ("msyh.ttc", "msyhbd.ttc", "segoeui.ttf", "trebuc.ttf", "georgia.ttf"):
            if (fonts / name).is_file():
                QFontDatabase.addApplicationFont(str(fonts / name))

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, {"APPDATA": folder.name})
        env.start()
        self.addCleanup(env.stop)
        self.controller = TrayController(self.app)
        self.card = self.controller.card
        self.addCleanup(self._close)

    def _close(self):
        self.controller.clock.stop()
        self.controller.tray.hide()
        self.controller.menu.close()
        self.card.close()
        self.controller.deleteLater()

    def test_five_distinct_patterns_celebrate_once_across_recall_and_mastery(self):
        card, tray = self.card, self.controller
        card.set_recall_enabled(True)
        expected = []
        with patch.object(card, "celebrate", wraps=card.celebrate) as feedback:
            for i in range(5):
                if i:
                    tray.next_sentence()
                expected.append(tray.current.id)
                if i % 2:
                    tray.toggle_mastered()
                card.reveal_answer()
                if not i % 2:
                    tray.toggle_mastered()
                card.set_view_mode("example")
                card.select_example(1)
                card.reveal_answer()
            self.assertEqual(sum(c.args == ("goal",) for c in feedback.call_args_list), 1)
        saved = load_config()
        self.assertEqual(saved.daily_ids, expected)
        self.assertEqual(saved.streak, 1)
        self.assertTrue(set(expected).issubset(saved.mastered))

    def test_midnight_rearms_recall_even_for_a_single_favorite(self):
        card, tray = self.card, self.controller
        sid = tray.current.id
        tray.config.favorites = [sid]
        tray.config.favorites_only = True
        card.set_recall_enabled(True)
        card.reveal_answer()
        self.assertTrue(card.answer_revealed)
        today = date.today()
        yesterday = today - timedelta(days=1)
        tray.config.study_log = {yesterday.isoformat(): [sid]}
        tray.day = yesterday
        tray._check_day()
        self.assertEqual(tray.current.id, sid)
        self.assertEqual(tray.config.daily_ids, [])
        self.assertFalse(card.answer_revealed)
        card.reveal_answer()
        self.assertEqual(load_config().daily_ids, [sid])
        self.assertEqual(tray.config.streak, 2)

    def test_opaque_chinese_slots_have_the_same_ink_on_light_and_dark_wallpapers(self):
        text = "Read [核心话题] today."
        for theme in THEMES.values():
            quote = QuoteText()
            quote.setFixedWidth(320)
            quote.set_sentence(self.controller.current, theme, SIZES["medium"], True, text=text)
            quote.fit_width(320)
            rect = next(_span_rects(quote._layout, quote._slot_ranges, quote._length)).toRect()
            rect.adjust(2, 4, -2, -4)
            self.assertGreater(rect.width(), 8)
            regions = []
            for bright in (False, True):
                quote.set_glass_progress(0.)
                quote.set_wallpaper_bright(bright)
                pixels = QPixmap(quote.size())
                pixels.fill(Qt.GlobalColor.transparent)
                quote.render(pixels, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
                regions.append(pixels.toImage().copy(rect))
            self.assertEqual(regions[0], regions[1], theme.name)
            quote.close()
