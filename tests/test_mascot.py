import base64
from contextlib import ExitStack
import os
from pathlib import Path
from types import SimpleNamespace
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QMovie, QPixmap, QRegion
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QWidget

from src import paths
from src.mascot import MascotWidget


def solid_image(path, color):
    image = QImage(40, 20, QImage.Format.Format_ARGB32)
    image.fill(QColor(color))
    assert image.save(str(path))


class MascotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.temp = Path(stack.enter_context(TemporaryDirectory()))
        stack.enter_context(patch.dict(os.environ, {"APPDATA": str(self.temp)}))
        self.bundled = self.temp / "bundle"
        self.bundled.mkdir()
        stack.enter_context(patch.object(paths, "bundled_mascots_dir", return_value=self.bundled))
        self.user = paths.user_mascots_dir()
        self.card = QWidget()
        self.addCleanup(self.dispose_card)
        self.card.resize(330, 160)
        self.pet = MascotWidget(self.card)
        self.pet.move(220, 1)
        self.card.show()
        self.app.processEvents()

    def dispose_card(self):
        self.card.close()
        self.card.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def center_color(self):
        image = self.pet.grab().toImage()
        return image.pixelColor(image.width() // 2, image.height() // 2).name()

    def test_user_idle_and_hover_never_borrow_bundled_happy(self):
        solid_image(self.bundled / "idle.png", "blue")
        solid_image(self.bundled / "happy.png", "yellow")
        self.user.mkdir(parents=True)
        solid_image(self.user / "idle.png", "red")
        solid_image(self.user / "hover.webp", "green")
        self.pet.reload(None)
        self.assertEqual(self.center_color(), "#ff0000")
        self.pet.set_hovered(True)
        self.assertEqual(QColor(self.center_color()).green(), 128)
        self.pet.celebrate("favorite")
        self.assertEqual(self.center_color(), "#ff0000")

    def test_named_selection_prefers_its_own_family_and_skips_corrupt_assets(self):
        solid_image(self.bundled / "idle.png", "blue")
        self.user.mkdir(parents=True)
        (self.user / "corrupt.png").write_bytes(b"broken")
        solid_image(self.user / "fox-idle.png", "red")
        solid_image(self.user / "fox-happy.png", "gold")
        solid_image(self.user / "cat-happy.png", "green")
        self.pet.reload("fox-idle.png")
        self.pet.celebrate("mastered")
        self.assertEqual(self.center_color(), "#ffd700")
        self.pet.reload("corrupt.png")
        self.assertEqual(self.center_color(), "#ffd700")

    def test_drop_preserves_existing_file_and_restores_single_character_after_restart(self):
        source = self.temp / "moon.png"
        solid_image(source, "lime")
        self.user.mkdir(parents=True)
        existing = self.user / source.name
        solid_image(existing, "purple")
        original = existing.read_bytes()
        selected = self.pet.install_file(source)
        self.assertNotEqual(selected, existing.name)
        self.assertEqual(existing.read_bytes(), original)
        self.assertEqual((self.user / selected).read_bytes(), source.read_bytes())
        self.assertEqual(self.pet.install_file(self.user / selected), selected)
        self.assertEqual(self.pet.install_file(source), selected)
        self.pet.reload(selected)
        self.pet.set_hovered(True)
        self.assertEqual(self.center_color(), "#00ff00")

    def test_invalid_drop_keeps_previous_character_and_files(self):
        source = self.temp / "good.png"
        solid_image(source, "orange")
        selected = self.pet.install_file(source)
        for filename, data in (("bad.png", b"fake"), ("fake.gif", source.read_bytes())):
            source = self.temp / filename
            source.write_bytes(data)
            with self.assertRaises(ValueError):
                self.pet.install_file(source)
            self.assertEqual(self.center_color(), "#ffa500")
            self.assertEqual([p.name for p in self.user.iterdir()], [selected])

    @unittest.skipUnless(os.name == "nt", "Windows filenames are case insensitive")
    def test_redrop_with_different_case_keeps_selected_character(self):
        self.user.mkdir(parents=True)
        solid_image(self.user / "idle.png", "red")
        solid_image(self.user / "FOX.PNG", "blue")
        external = self.temp / "fox.png"
        external.write_bytes((self.user / "FOX.PNG").read_bytes())
        selected = self.pet.install_file(external)
        self.pet.reload(selected)
        self.assertEqual(self.center_color(), "#0000ff")

    def test_incomplete_copy_leaves_no_staging_file_and_keeps_active_character(self):
        source = self.temp / "fox.png"
        solid_image(source, "red")
        selected = self.pet.install_file(source)
        original = (self.user / selected).read_bytes()
        solid_image(source, "blue")

        def interrupted_copy(input_file, output):
            output.write(input_file.read(12))
            raise OSError("disk full")

        with patch("src.mascot.shutil.copyfileobj", interrupted_copy):
            with self.assertRaises(ValueError):
                self.pet.install_file(source)
        self.assertEqual(self.center_color(), "#ff0000")
        self.assertEqual(list(self.user.iterdir()), [self.user / selected])
        self.assertEqual((self.user / selected).read_bytes(), original)

    def test_non_square_picture_fits_in_96_logical_pixels_at_native_density(self):
        solid_image(self.bundled / "idle.png", "red")
        self.pet.reload(None)
        for scale in (1, 1.25, 1.5, 2):
            with self.subTest(scale=scale):
                surface = QPixmap(round(self.pet.width() * scale), round(self.pet.height() * scale))
                surface.setDevicePixelRatio(scale)
                surface.fill(Qt.GlobalColor.transparent)
                with patch("src.mascot.monotonic", return_value=self.pet._started):
                    self.pet.render(surface, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
                image = surface.toImage()
                # Measure ink coverage on both axes at the neutral pose.
                row = sum(image.pixelColor(x, image.height() // 2).alphaF() for x in range(image.width()))
                column = sum(image.pixelColor(image.width() // 2, y).alphaF() for y in range(image.height()))
                self.assertAlmostEqual(row, 96 * scale, delta=.12)
                self.assertAlmostEqual(column, 48 * scale, delta=.12)

    def test_gif_and_breathing_stop_when_hidden_and_resume_on_show(self):
        # A two-frame GIF89a with a Netscape looping application extension.
        data = base64.b64decode("R0lGODlhAQABAIEAAP8AAAAAAAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQACgAAACwAAAAAAQABAAAIBAABBAQAIfkEAAoAAAAsAAAAAAEAAQCBAP8AAAAAAAAAAAAACAQAAQQEADs=")
        gif_path = self.bundled / "idle.gif"
        gif_path.write_bytes(data)
        self.pet.reload(None)
        timer = self.pet.findChild(QTimer)
        movie = self.pet.findChild(QMovie)
        self.assertIsNotNone(movie)
        self.assertEqual(movie.state(), QMovie.MovieState.Running)
        self.assertTrue(QSignalSpy(movie.frameChanged).wait(500))
        self.assertTrue(timer.isActive())
        self.card.hide()
        self.assertNotEqual(movie.state(), QMovie.MovieState.Running)
        self.assertFalse(timer.isActive())
        self.card.show()
        self.assertEqual(movie.state(), QMovie.MovieState.Running)
        self.assertTrue(timer.isActive())
        # Windows users can replace the active file before asking the tray to reload.
        gif_path.unlink()
        solid_image(self.bundled / "idle.png", "red")
        self.pet.reload(None)
        self.assertEqual(self.center_color(), "#ff0000")

    def test_happy_hop_at_top_of_breath_keeps_the_whole_sprite_visible(self):
        image = QImage(96, 96, QImage.Format.Format_ARGB32)
        image.fill(QColor("red"))
        self.assertTrue(image.save(str(self.bundled / "idle.png")))
        self.pet.reload(None)
        self.pet._started = 100.0 - 2.1
        self.pet._hop_since = 100.0 - .1
        for scale in (1, 1.25, 1.5, 2):
            surface = QPixmap(round(self.pet.width()*scale), round(self.pet.height()*scale))
            surface.setDevicePixelRatio(scale)
            surface.fill(Qt.GlobalColor.transparent)
            with patch("src.mascot.monotonic", return_value=100.0):
                self.pet.render(surface, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
            pixels = surface.toImage()
            alpha = lambda x,y: pixels.pixelColor(x,y).alpha()
            w,h = pixels.width(),pixels.height()
            self.assertFalse(any(alpha(x,0) or alpha(x,h-1) for x in range(w)))
            self.assertFalse(any(alpha(0,y) or alpha(w-1,y) for y in range(h)))
            area = sum(alpha(x,y) for x in range(w) for y in range(h))/255
            self.assertAlmostEqual(area, (96*scale)**2, delta=8*scale)

    def test_study_actions_show_position_aware_speech_and_a_happy_pose(self):
        for name, color in (("idle","red"),("happy","yellow")):
            solid_image(self.bundled / (name + ".png"), color)
        self.pet.reload(None)
        for position in ("opening","body","ending"):
            sentence = SimpleNamespace(position=position)
            lines = set()
            for action in ("template","example","reveal","mastered","goal"):
                self.pet.celebrate(action, sentence)
                lines.add(self.pet._bubble.message)
                self.assertIs(self.pet._sprite, self.pet._poses["happy"])
            self.assertEqual(len(lines),5)
            self.assertIn("五句",self.pet._bubble.message)

    def test_click_bubble_follows_mascot_and_dismisses(self):
        QTest.mouseClick(self.pet, Qt.MouseButton.LeftButton)
        bubble = self.card.findChild(QWidget, "mascotBubble")
        self.assertTrue(bubble.isVisible())
        self.assertIs(bubble.parentWidget(), self.card)
        self.assertTrue(bubble.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents))
        self.assertLess(bubble.x(), self.pet.x())
        x = bubble.x()
        self.pet.move(150, 0)
        self.assertLess(bubble.x(), x)
        QTest.qWait(2650)
        self.assertFalse(bubble.isVisible())

    def test_page_family_is_default_when_no_file_is_selected(self):
        solid_image(self.bundled / "idle.png", "blue")
        solid_image(self.bundled / "page-idle.png", "red")
        self.pet.reload(None)
        self.assertEqual(self.center_color(), "#ff0000")

    def test_double_click_shows_page_bonus_easter_egg(self):
        solid_image(self.bundled / "page-idle.png", "red")
        self.pet.reload(None)
        QTest.mouseDClick(self.pet, Qt.MouseButton.LeftButton)
        self.assertIn("书页精灵", self.pet._bubble.message)

    def test_double_click_release_keeps_easter_egg_and_next_click_works(self):
        solid_image(self.bundled / "page-idle.png", "red")
        self.pet.reload(None)
        with patch("src.mascot.monotonic", return_value=100.0):
            QTest.mousePress(self.pet, Qt.MouseButton.LeftButton)
            QTest.mouseRelease(self.pet, Qt.MouseButton.LeftButton)
            self.assertNotIn("书页精灵", self.pet._bubble.message)

            QTest.mouseDClick(self.pet, Qt.MouseButton.LeftButton)
            self.assertIn("书页精灵", self.pet._bubble.message)
            QTest.mouseRelease(self.pet, Qt.MouseButton.LeftButton)
            self.assertIn("书页精灵", self.pet._bubble.message)

            QTest.mousePress(self.pet, Qt.MouseButton.LeftButton)
            QTest.mouseRelease(self.pet, Qt.MouseButton.LeftButton)
            self.assertNotIn("书页精灵", self.pet._bubble.message)

    def test_builtin_choice_ignores_user_files_and_keeps_poses_together(self):
        self.user.mkdir(parents=True)
        solid_image(self.user / "inkdrop-idle.png", "red")
        for name, color in (("idle", "blue"), ("hover", "green"), ("happy", "yellow")):
            solid_image(self.bundled / f"inkdrop-{name}.png", color)
        self.pet.reload(":builtin:inkdrop")
        self.assertEqual(self.center_color(), "#0000ff")
        self.pet.set_hovered(True)
        self.assertEqual(QColor(self.center_color()).green(), 128)
        self.pet.celebrate("favorite")
        self.assertEqual(self.center_color(), "#ffff00")

    def test_double_click_follows_actual_loaded_family(self):
        solid_image(self.bundled / "page-idle.png", "red")
        solid_image(self.bundled / "inkdrop-idle.png", "blue")
        for selection, page_bonus in ((":builtin:page", True), (":builtin:inkdrop", False)):
            self.pet.reload(selection)
            QTest.mouseDClick(self.pet, Qt.MouseButton.LeftButton)
            self.assertEqual("书页精灵" in self.pet._bubble.message, page_bonus)
            QTest.mouseRelease(self.pet, Qt.MouseButton.LeftButton)
            self.assertEqual("书页精灵" in self.pet._bubble.message, page_bonus)
        self.user.mkdir(parents=True)
        solid_image(self.user / "other.png", "green")
        self.pet.reload("missing.png")
        QTest.mouseDClick(self.pet, Qt.MouseButton.LeftButton)
        self.assertNotIn("书页精灵", self.pet._bubble.message)

    def test_missing_builtin_does_not_select_another_family(self):
        solid_image(self.bundled / "page-idle.png", "red")
        self.pet.reload(":builtin:inkdrop")
        self.assertFalse(self.pet._poses)
        QTest.mouseDClick(self.pet, Qt.MouseButton.LeftButton)
        self.assertNotIn("书页精灵", self.pet._bubble.message)

    def test_example_feedback_uses_the_selected_topic_and_the_teaching_pose(self):
        for name, color in (("idle", "red"), ("hover", "blue"), ("happy", "yellow")):
            solid_image(self.bundled / (name + ".png"), color)
        self.pet.reload(None)
        sentence = SimpleNamespace(position="opening", pattern_name="介词短语前置倒装")
        self.pet.celebrate("example", sentence, topic="城市绿化")
        self.assertIs(self.pet._sprite, self.pet._poses["hover"])
        self.assertIn("城市绿化", self.pet._bubble.message)
        self.assertIn("倒装", self.pet._bubble.message)
        self.pet.celebrate("mastered", sentence)
        self.assertIs(self.pet._sprite, self.pet._poses["happy"])
