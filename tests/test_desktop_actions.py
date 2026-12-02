"""Exercise the speaker and quick reference through the card and tray."""

import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src import tts
from src.config import load_config
from src.paths import user_data_dir
from src.themes import THEMES
from src.tray import TrayController


class DesktopActionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        profile = patch.dict(os.environ, {"APPDATA": folder.name})
        profile.start()
        self.addCleanup(profile.stop)
        self.tray = TrayController(self.app)
        self.card = self.tray.card
        self.addCleanup(self._close)

    def _close(self):
        self.tray.clock.stop()
        self.tray.menu.close()
        if getattr(self.tray, "browser", None) is not None:
            self.tray.browser.close()
        self.tray.tray.hide()
        self.card.close()
        self.tray.deleteLater()
        self.app.processEvents()

    def wait_for(self, predicate):
        deadline = time.monotonic() + 5
        while not predicate() and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertTrue(predicate())

    def test_menu_and_card_shortcut_open_one_finder_and_pick_outside_the_daily_filter(self):
        tray = self.tray
        tray._set_preference("level", "CET4")
        target = next(s for s in tray.sentences if s.level == "CET6")
        self.card.customContextMenuRequested.emit(QPoint(30, 30))
        self.app.processEvents()
        self.assertIs(self.app.activePopupWidget(), tray.menu)
        action = next((a for a in tray.menu.actions() if "考前速查" in a.text()), None)
        self.assertIsNotNone(action)
        tray.menu.close()
        self.card.hide()
        action.trigger()
        self.wait_for(lambda: tray.browser.isVisible())
        finder = tray.browser
        finder.search.setText(target.examples[-1].en)
        self.assertEqual(finder.results.count(), 1)
        row = finder.results.item(0)
        QTest.mouseClick(finder.results.viewport(), Qt.MouseButton.LeftButton,
                         pos=finder.results.visualItemRect(row).center())
        self.wait_for(lambda: self.card.isVisible() and not finder.isVisible())
        self.assertEqual(tray.current.id, target.id)
        self.assertEqual(self.card.sentence.id, target.id)
        self.assertEqual(load_config().level, "CET4")
        self.assertEqual(load_config().daily_ids, [])
        self.card.activateWindow()
        self.card.setFocus()
        self.app.processEvents()
        QTest.keyClick(self.card, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
        self.wait_for(finder.isVisible)
        self.assertIs(tray.browser, finder)
        self.wait_for(finder.search.hasFocus)

    def test_open_finder_tracks_theme_favorites_and_reloaded_custom_entries(self):
        tray = self.tray
        tray.open_browser()
        finder = tray.browser
        finder.favorites_only.click()
        self.assertEqual(finder.results.count(), 0)
        tray.toggle_favorite()
        self.assertEqual(finder.results.count(), 1)
        tray._set_preference("favorites_only", True)
        tray.toggle_favorite()
        self.assertEqual(finder.results.count(), 0)
        tray._set_preference("theme", "astral_night")
        self.app.processEvents()
        self.assertEqual(finder.grab().toImage().pixelColor(2, 2).name().upper(), THEMES["astral_night"].surface)
        finder.favorites_only.click()
        custom = {"id": "personal-qa", "level": "IELTS", "category": "复习", "en": "Ideas take time.",
                  "highlights": ["take time"], "template": "[想法] take time.", "zh": "想法需要时间。",
                  "tip": "搭配具体例子。", "topics": ["独立思考"]}
        (user_data_dir() / "custom_sentences.json").write_text(json.dumps([custom]), encoding="utf-8")
        tray.reload_library()
        finder.search.setText("ideas take time.")
        self.assertEqual(finder.results.count(), 1)
        QTest.keyClick(finder.search, Qt.Key.Key_Return)
        self.assertEqual(self.card.sentence.id, custom["id"])

    def test_finder_stays_above_a_pinned_card_and_unpins_with_it(self):
        tray = self.tray
        tray._set_preference("window_mode", "top")
        tray.open_browser()
        self.assertTrue(tray.browser.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        tray._set_preference("window_mode", "desktop")
        self.assertTrue(tray.browser.isVisible())
        self.assertFalse(tray.browser.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)

    def test_dock_speaks_example_text_and_cancels_stale_playback(self):
        # The offscreen platform has no real pointer over the dock while the
        # helper starts. Hold the same hover state a user has during each click.
        hovering = patch.object(self.card, "_cursor_inside", return_value=True)
        hovering.start()
        self.addCleanup(hovering.stop)
        self.card._set_expanded(True)
        self.card._animation.setCurrentTime(self.card._animation.duration())
        self.app.processEvents()
        speaker = self.card._details.speaker
        self.assertTrue(speaker.isVisible() and speaker.isEnabled())
        output = self.root / "utterance"
        # A silent local consumer verifies the exact data given to the speech
        # process while exercising the normal button, cancellation and UI signals.
        helper = ("import pathlib,sys,time; data=sys.stdin.buffer.read(); out=pathlib.Path(sys.argv[1]); "
                  "staged=out.with_suffix('.tmp'); staged.write_bytes(data); staged.replace(out); time.sleep(8)")
        command = (sys.executable, ["-c", helper, str(output)])
        with patch.object(tts, "_speech_command", return_value=command):
            speaker.click()
            self.assertTrue(speaker.isChecked())
            self.wait_for(output.exists)
            self.assertEqual(output.read_text(encoding="utf-8"), self.tray.current.examples[0].en)
            speaker.click()
            self.assertFalse(speaker.isChecked())
            self.assertFalse(self.tray.speech.is_speaking)
            output.unlink()
            self.card.select_example(1)
            speaker.click()
            self.wait_for(output.exists)
            self.assertEqual(output.read_text(encoding="utf-8"), self.tray.current.examples[1].en)
            self.card.select_example(0)
            self.assertFalse(self.tray.speech.is_speaking)
            self.assertFalse(speaker.isChecked())
            speaker.click()
            self.card.hide()
            self.assertFalse(self.tray.speech.is_speaking)
