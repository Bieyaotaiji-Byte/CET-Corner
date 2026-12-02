import os
import subprocess
import sys
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QToolButton

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import Config
from src.data_loader import read_library
from src.paths import bundled_data_path
from src.reading import QuoteText
from src.themes import SIZES, THEMES
from src.widget import CardWidget


@unittest.skipUnless(sys.platform == "win32", "Native Windows window layering")
class NativeCardLayerTests(unittest.TestCase):
    def test_switching_layer_keeps_native_window_visibility_focus_and_position(self):
        # Qt selects its platform once per process. Keep the main suite offscreen.
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--native-card-layer"],
                                env=dict(os.environ, QT_QPA_PLATFORM="windows"),
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def probe_window_layer(self):
        import ctypes
        from ctypes import wintypes

        app = QApplication.instance() or QApplication([])
        self.assertEqual(app.platformName(), "windows")
        config = Config(surface_style="card", show_mascot=False, window_mode="desktop")
        card = CardWidget(config)
        self.addCleanup(card.close)
        card.set_sentence(read_library(bundled_data_path(), builtin=True)[0])
        card.show()
        app.processEvents()
        hwnd = int(card.winId())
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetWindowLongW.restype = wintypes.LONG
        user32.GetForegroundWindow.restype = wintypes.HWND
        for visible in (True, False):
            if visible:
                card._set_expanded(True)
                card._animation.setCurrentTime(card._animation.duration())
            else:
                card.hide()
            app.processEvents()
            original_geometry = card.geometry()
            foreground = user32.GetForegroundWindow()
            for mode in ("top", "desktop"):
                config.window_mode = mode
                card.apply_settings()
                app.processEvents()
                style = user32.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
                self.assertEqual(bool(style & 8), mode == "top",
                                 f"{mode=} {visible=} {style=:#x} DPR={card.devicePixelRatioF()}")
                self.assertEqual(int(card.winId()), hwnd)
                self.assertEqual(card.geometry(), original_geometry)
                self.assertEqual(card.isVisible(), visible)
                self.assertEqual(card._expanded, visible)
                self.assertEqual(user32.GetForegroundWindow(), foreground)


class CardPolishTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])
        fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        for name in ("msyh.ttc", "msyhbd.ttc", "georgia.ttf", "georgiab.ttf"):
            if (fonts / name).is_file():
                QFontDatabase.addApplicationFont(str(fonts / name))
        cls.library = read_library(bundled_data_path(), builtin=True)

    def open_card(self, **options):
        card = CardWidget(Config(surface_style="card", **options))
        self.addCleanup(card.close)
        card.set_sentence(self.library[0])
        card.show()
        card._set_expanded(True)
        card._animation.setCurrentTime(card._animation.duration())
        self.app.processEvents()
        return card

    def test_speaker_targets_selected_english_and_cancels_before_a_change(self):
        card = self.open_card()
        first, second = self.library[0].examples
        speaker = card._details.dock.findChild(QToolButton)
        self.assertIsNotNone(speaker)
        self.assertIn("朗读", speaker.toolTip())
        requests = QSignalSpy(card.speech_requested)
        QTest.mouseClick(speaker, Qt.MouseButton.LeftButton)
        self.assertEqual(requests.count(), 1)
        card.set_speaking(True)
        self.assertTrue(speaker.isChecked())
        self.assertIn("停止", speaker.toolTip())
        old = []
        card.speech_cancel_requested.connect(lambda: old.append(card.spoken_example()))
        card.apply_settings()
        card.set_view_mode("example")
        card.select_example(0)
        self.assertEqual(old, [])
        card.select_example(1)
        self.assertEqual(old, [first.en])
        self.assertEqual(card.spoken_example(), second.en)
        card.set_speaking(True)
        card.set_sentence(replace(card.sentence, tip="更新用法"))
        self.assertEqual(card.spoken_example(), second.en)
        self.assertEqual(old, [first.en])
        card.set_sentence(self.library[1])
        self.assertEqual(old, [first.en, second.en])
        card.set_speaking(True)
        card.hide()
        self.assertEqual(old[-1], self.library[1].examples[0].en)
        self.assertFalse(speaker.isChecked())
        card.set_sentence(None)
        self.assertEqual(card.spoken_example(), "")

    def test_playback_pose_survives_hover_leave_and_brief_feedback(self):
        card = self.open_card()
        pet = card._mascot
        pet.set_hovered(False)
        self.assertTrue(hasattr(card, "set_speaking"))
        card.set_speaking(True)
        pet.set_hovered(False)
        self.assertIs(pet._sprite, pet._poses["hover"])
        pet.celebrate("mastered", card.sentence)
        self.assertIs(pet._sprite, pet._poses["happy"])
        pet.dismiss()
        self.assertIs(pet._sprite, pet._poses["hover"])
        card.set_speaking(False)
        self.assertIs(pet._sprite, pet._poses["idle"])

    def test_study_tooltips_describe_current_view_and_copy_gestures(self):
        card = self.open_card()
        self.assertIn("当前", card._mode_buttons["template"].toolTip())
        self.assertIn("切换", card._mode_buttons["example"].toolTip())
        card.set_view_mode("example")
        self.assertIn("当前", card._example_buttons[0].toolTip())
        self.assertIn(card.sentence.examples[1].topic, card._example_buttons[1].toolTip())
        self.assertEqual(card._mode_buttons["example"].text(), "真题套用")
        copy = card._details.buttons[2].toolTip()
        for word in ("单击", "范例", "右键", "全套"):
            self.assertIn(word, copy)
        card.set_recall_enabled(True)
        self.assertIn("关闭", card._details.buttons[1].toolTip())

    def test_only_literal_highlights_are_emphasized_in_templates_and_examples(self):
        quote = QuoteText()
        self.addCleanup(quote.close)
        sentence = replace(self.library[0], highlights=("a useful phrase",))
        for template, text in ((True, "Here [English slot] is a useful phrase."),
                               (False, "Here is a useful phrase for practice."),
                               (True, "A legacy [slot] uses different words.")):
            with self.subTest(text=text):
                quote.set_sentence(sentence, THEMES["warm_paper"], SIZES["medium"], False,
                                   text=text, template=template)
                self.assertEqual(quote._layout.font().weight(), QFont.Weight.Normal)
                emphasis = [(r.start, r.length) for r in quote._layout.formats()
                            if r.format.fontWeight() >= QFont.Weight.DemiBold]
                self.assertEqual(emphasis, [(text.index("a useful phrase"), 15)]
                                 if "a useful phrase" in text else [])

    def test_header_keeps_full_names_and_date_while_dock_wraps(self):
        for width in (255, 330, 444):
            with self.subTest(width=width):
                class Screen:
                    def availableGeometry(self):
                        return QRect(0, 0, width, 900)

                with patch.object(CardWidget, "_screen", return_value=Screen()):
                    card = self.open_card(font_size="large", show_countdown=True,
                                          exam_date=(date.today() + timedelta(days=123)).isoformat())
                    card.set_sentence(max(self.library, key=lambda s: len(s.pattern_name)))
                    card._entrance.setCurrentTime(card._entrance.duration())
                    self.app.processEvents()
                    self.assertEqual(card._pattern.text(), card.sentence.pattern_name)
                    self.assertEqual(card._countdown.text(), "距四六级 123 天")
                    items = (card._nameplate, card._position_strip, card._pattern,
                             card._countdown, card._tools)
                    for i, item in enumerate(items):
                        self.assertTrue(card._header.rect().contains(item.geometry()))
                        box = QRect(item.mapTo(card, QPoint()), item.size())
                        self.assertFalse(box.adjusted(-5, -5, 5, 5).intersects(card._mascot.geometry()))
                        for other in items[:i]:
                            self.assertFalse(item.geometry().adjusted(-3, -2, 3, 2).intersects(other.geometry()))
                    controls = card._details.dock.findChildren(QToolButton) + card._details.buttons
                    self.assertEqual(len(controls), 6)
                    for i, button in enumerate(controls):
                        self.assertTrue(card._details.dock.rect().contains(button.geometry()))
                        self.assertGreaterEqual(min(button.width(), button.height()), 28)
                        for other in controls[:i]:
                            self.assertFalse(button.geometry().intersects(other.geometry()))


if __name__ == "__main__" and "--native-card-layer" in sys.argv:
    unittest.main(argv=[sys.argv[0], "NativeCardLayerTests.probe_window_layer"])
