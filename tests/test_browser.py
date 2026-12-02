import os
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from src.categories import CATEGORIES
from src.data_loader import Example, Sentence
from src.themes import THEMES


FIRST = Sentence(
    "first", "CET4", "万能开头", "Campus writers meet.", "校园作家相约。",
    "[主题] matters.", "尝试倒装来强调观点", ("成长",), (), pattern_name="首尾呼应", template_zh="[主题]至关重要。",
    examples=(Example("日常", "Campus writers meet.", "校园作家相约。"),
              Example("交换生", "A café hosts guests.", "客人来了。"),
              Example("天文", "Straße", "远方有星。")),
)
SECOND = replace(FIRST, id="second", level="CET6", category="万能结尾", pattern_name="展望")
CUSTOM = replace(FIRST, id="my:original", level="自选", category="自己的分类", pattern_name="自拟")


class SearchTests(unittest.TestCase):
    def test_query_covers_each_field_including_later_examples_and_their_topics(self):
        from src.browser import PatternIndex

        index = PatternIndex([FIRST])
        for query in ("首尾呼应", "ＭＡＴＴＥＲＳ", "至关重要", "WRITERS", "相约", "成长",
                      "交换生", "guests", "客人", "天文", " STRASSE  ", "远方", "cafe\u0301  成长", "倒装"):
            with self.subTest(query=query):
                self.assertEqual(index.find(query), [FIRST])
        self.assertEqual(index.find("校园  missing"), [])


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])
        fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        for name in ("msyh.ttc", "msyhbd.ttc"):
            if (fonts / name).is_file():
                QFontDatabase.addApplicationFont(str(fonts / name))

    def setUp(self):
        from src.browser import PatternBrowser

        self.browser = PatternBrowser()
        self.addCleanup(self.browser.close)
        self.chosen = []
        self.browser.pattern_selected.connect(self.chosen.append)
        self.browser.set_library([FIRST, SECOND, CUSTOM], [SECOND.id, CUSTOM.id])
        self.browser.show()
        self.browser.focus_search()
        self.app.processEvents()

    def test_filters_intersect_and_favorites_refresh_live(self):
        b = self.browser
        self.assertEqual([b.category.itemData(i) for i in range(1, b.category.count())],
                         [*CATEGORIES, "自己的分类"])
        QTest.keyClicks(b.search, "WRITERS")
        b.level.setCurrentIndex(b.level.findData("CET6"))
        QTest.mouseClick(b.favorites_only, Qt.MouseButton.LeftButton)
        self.assertEqual(b.results.model().rowCount(), 1)
        b.category.setCurrentIndex(b.category.findData("万能开头"))
        self.assertEqual(b.results.model().rowCount(), 0)
        self.assertTrue(b.empty.isVisible())
        b.category.setCurrentIndex(0)
        b.set_favorites([])
        self.assertTrue(b.empty.isVisible())
        b.set_favorites([SECOND.id])
        self.assertEqual(b.results.model().rowCount(), 1)
        self.assertFalse(b.empty.isVisible())
        self.assertEqual(self.chosen, [])

    def test_reload_retains_valid_filters_and_drops_removed_custom_filters(self):
        b = self.browser
        b.search.setText("成长")
        b.level.setCurrentIndex(b.level.findData("自选"))
        b.category.setCurrentIndex(b.category.findData("自己的分类"))
        b.set_library([CUSTOM], [])
        self.assertEqual((b.level.currentData(), b.category.currentData()), ("自选", "自己的分类"))
        b.set_library([FIRST], [])
        self.assertEqual((b.level.currentData(), b.category.currentData()), (None, None))
        self.assertEqual(b.search.text(), "成长")
        self.assertEqual(b.results.model().rowCount(), 1)
        self.assertEqual(self.chosen, [])

    def test_opening_a_large_finder_on_a_small_screen_keeps_its_frame_in_bounds(self):
        work_area = QRect(0, 0, 500, 400)
        self.browser.hide()
        self.browser.resize(570, 590)
        self.browser.move(400, 200)
        with patch.object(self.browser, "screen") as screen:
            screen.return_value.availableGeometry.return_value = work_area
            self.browser.show()
            self.app.processEvents()
        self.assertTrue(work_area.contains(self.browser.frameGeometry()))
        self.assertTrue(self.browser.results.isVisible())

    def test_only_click_or_enter_chooses_the_exact_id_once(self):
        b = self.browser
        results = b.results
        target = results.model().index(2, 0)
        results.setCurrentIndex(target)
        self.assertEqual(self.chosen, [])
        QTest.mouseClick(results.viewport(), Qt.MouseButton.LeftButton, pos=results.visualRect(target).center())
        self.assertEqual(self.chosen, ["my:original"])
        QTest.keyClick(results, Qt.Key.Key_Up)
        QTest.keyClick(results, Qt.Key.Key_Return)
        self.assertEqual(self.chosen, ["my:original", "second"])
        b.focus_search()
        b.search.setText("呼应")
        QTest.keyClick(b.search, Qt.Key.Key_Return)
        self.assertEqual(self.chosen, ["my:original", "second", "first"])
        b.search.setText("不存在")
        QTest.keyClick(b.search, Qt.Key.Key_Return)
        self.assertEqual(self.chosen, ["my:original", "second", "first"])
        self.assertTrue(b.isVisible())

    def test_long_custom_skeleton_wraps_and_theme_changes_while_open(self):
        b = self.browser
        b.resize(350, 380)
        b.set_library([FIRST, replace(CUSTOM, template="word" * 130 + " <标签>")], [])
        self.app.processEvents()
        self.assertGreater(b.results.sizeHintForRow(1), b.results.sizeHintForRow(0) * 2)
        self.assertEqual(b.results.horizontalScrollBar().maximum(), 0)
        narrow_height = b.results.visualRect(b.results.model().index(1, 0)).height()
        b.resize(640, 480)
        self.app.processEvents()
        self.assertLess(b.results.visualRect(b.results.model().index(1, 0)).height(), narrow_height)
        for theme in THEMES.values():
            b.set_theme(theme)
            self.app.processEvents()
            self.assertEqual(b.grab().toImage().pixelColor(2, 2).name().upper(), theme.surface)
        self.assertEqual(self.chosen, [])
