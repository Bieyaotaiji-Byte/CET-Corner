import os
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QPushButton, QToolButton

from src.config import Config, load_config
from src.data_loader import read_library
from src.paths import bundled_data_path
from src.reading import DetailsPanel, QuoteText
from src.themes import SIZES, THEMES
from src.tray import TrayController
from src.widget import CardWidget


class DesktopAppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])
        # Qt's offscreen platform on Windows starts without system fonts.
        from PySide6.QtGui import QFontDatabase
        fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        for name in ("consola.ttf", "consolab.ttf", "msyh.ttc", "msyhbd.ttc", "georgia.ttf"):
            if (fonts / name).is_file():
                QFontDatabase.addApplicationFont(str(fonts / name))
        cls.sentence = read_library(bundled_data_path(), builtin=True)[0]

    def test_card_appears_on_hover_and_can_be_made_permanent(self):
        settings = Config(surface_style="floating")
        card = CardWidget(settings)
        self.addCleanup(card.close)
        card.set_sentence(self.sentence)
        card.show()
        self.app.processEvents()

        def surface_alpha():
            image = card.grab().toImage()
            scale = image.devicePixelRatio()
            # Sample the clear left padding inside the glass, away from any text.
            return image.pixelColor(round((card.SHADOW_MARGIN + 7) * scale),
                                    round(card.height() * scale / 2)).alpha()

        self.assertEqual(surface_alpha(), 0)
        compact_height = card.height()
        card._set_expanded(True)
        card._animation.setCurrentTime(card._animation.duration())
        self.app.processEvents()
        self.assertGreater(surface_alpha(), 100)
        self.assertGreater(card.height(), compact_height)
        self.assertTrue(all(b.isVisible() and not b.icon().isNull()
                            for b in card.findChildren(QPushButton)))
        card._set_expanded(False)
        card._animation.setCurrentTime(card._animation.duration())
        self.app.processEvents()
        self.assertEqual(card.height(), compact_height)
        self.assertEqual(surface_alpha(), 0)

        settings.surface_style = "card"
        card.apply_settings()
        self.app.processEvents()
        self.assertGreater(surface_alpha(), 100)
        image = card.grab().toImage()
        self.assertEqual(image.pixelColor(0, 0).alpha(), 0)

    def test_tray_style_and_hover_pin_persist_through_the_normal_actions(self):
        with TemporaryDirectory() as profile, patch.dict(os.environ, {"APPDATA": profile}):
            controller = TrayController(self.app)
            try:
                def choose(field, value):
                    group = controller.choices[field][1]
                    next(a for a in group.actions() if a.data() == value).trigger()

                choose("surface_style", "card")
                self.assertEqual(load_config().surface_style, "card")
                controller.card._set_expanded(True)
                controller.card._animation.setCurrentTime(controller.card._animation.duration())
                self.app.processEvents()
                tools = [b for b in controller.card.findChildren(QToolButton)
                         if b.isVisible() and not b.icon().isNull()]
                pin = next(b for b in tools if "置顶" in b.toolTip() or "置顶" in b.accessibleName())
                pin.click()
                self.assertEqual(load_config().window_mode, "top")
                self.assertTrue(controller.card.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
                self.assertTrue(pin.isVisible())
                pin.click()
                self.assertEqual(load_config().window_mode, "desktop")
                choose("surface_style", "floating")
                self.assertEqual(load_config().surface_style, "floating")
            finally:
                controller.clock.stop()
                controller.menu.close()
                controller.tray.hide()
                controller.card.close()
                controller.deleteLater()

    def test_reversing_a_hover_transition_keeps_the_current_height(self):
        card = CardWidget(Config())
        self.addCleanup(card.close)
        card.set_sentence(self.sentence)
        card.show()
        self.app.processEvents()
        compact = card.height()
        card._set_expanded(True)
        card._animation.setCurrentTime(70)
        midway = card.height()
        self.assertGreater(midway, compact)
        card._set_expanded(False)
        self.assertEqual(card.height(), midway)
        card._animation.setCurrentTime(card._animation.duration())
        self.assertEqual(card.height(), compact)

    def test_tray_builtin_choice_persists_and_ignores_same_named_user_file(self):
        from PySide6.QtGui import QColor, QImage
        from src import paths

        with TemporaryDirectory() as profile, patch.dict(os.environ, {"APPDATA": profile}):
            bundled = Path(profile) / "bundled"
            bundled.mkdir()
            user = paths.user_mascots_dir()
            user.mkdir(parents=True)
            for target, color in ((bundled / "page-idle.png", "yellow"),
                                  (bundled / "inkdrop-idle.png", "blue"),
                                  (user / "inkdrop-idle.png", "red")):
                image = QImage(40, 20, QImage.Format.Format_ARGB32)
                image.fill(QColor(color))
                self.assertTrue(image.save(str(target)))
            with patch.object(paths, "bundled_mascots_dir", return_value=bundled):
                controller = TrayController(self.app)
                try:
                    group = controller.choices["mascot_file"][1]
                    next(a for a in group.actions() if a.data() == ":builtin:inkdrop").trigger()
                    self.assertEqual(load_config().mascot_file, ":builtin:inkdrop")
                    self.assertEqual(controller.card._mascot._sprite.still.toImage().pixelColor(1, 1).name(),
                                     "#0000ff")
                finally:
                    controller.clock.stop()
                    controller.menu.close()
                    controller.tray.hide()
                    controller.card.close()
                    controller.deleteLater()
                restored = TrayController(self.app)
                try:
                    self.assertEqual(restored.card._mascot._sprite.still.toImage().pixelColor(1, 1).name(),
                                     "#0000ff")
                    restored.reload_directory_mascot()
                    self.assertIsNone(load_config().mascot_file)
                    self.assertEqual(restored.card._mascot._sprite.still.toImage().pixelColor(1, 1).name(),
                                     "#ff0000")
                finally:
                    restored.clock.stop()
                    restored.menu.close()
                    restored.tray.hide()
                    restored.card.close()
                    restored.deleteLater()

    def test_tray_motion_settings_and_webp_drop_use_copy_semantics(self):
        from PySide6.QtCore import QMimeData, QPoint, QPointF, QUrl
        from PySide6.QtGui import QColor, QDragEnterEvent, QDropEvent, QImage
        from src.paths import user_mascots_dir

        with TemporaryDirectory() as profile, patch.dict(os.environ, {"APPDATA": profile}):
            controller = TrayController(self.app)
            card = controller.card
            try:
                group = controller.choices["mascot_file"][1]
                next(a for a in group.actions() if a.data() == ":builtin:page").trigger()
                controller.menu.aboutToShow.emit()
                for action in (controller.mascot_action, controller.typing_action, controller.particles_action):
                    action.trigger()
                saved = load_config()
                self.assertFalse(saved.show_mascot or saved.particles_enabled or saved.typewriter_enabled)
                self.assertFalse(card._mascot.isVisible())
                source = Path(profile) / "新同桌.webp"
                image = QImage(48, 32, QImage.Format.Format_ARGB32)
                image.fill(QColor("#24cbbd"))
                self.assertTrue(image.save(str(source), "WEBP"))
                mime = QMimeData()
                mime.setUrls([QUrl.fromLocalFile(str(source))])
                buttons, keys = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
                def drag_enter(actions):
                    try:
                        return QDragEnterEvent(QPointF(50, 50), actions, mime, buttons, keys)
                    except TypeError:  # Qt versions with only the integer-position overload.
                        return QDragEnterEvent(QPoint(50, 50), actions, mime, buttons, keys)

                enter = drag_enter(Qt.DropAction.MoveAction)
                self.app.sendEvent(card, enter)
                self.assertFalse(enter.isAccepted(), "An image import must not negotiate removal of the source")
                allowed = Qt.DropAction.CopyAction | Qt.DropAction.MoveAction
                enter = drag_enter(allowed)
                self.app.sendEvent(card, enter)
                self.assertTrue(enter.isAccepted())
                drop = QDropEvent(QPointF(50, 50), allowed, mime, buttons, keys)
                self.app.sendEvent(card, drop)
                self.assertTrue(drop.isAccepted())
                self.assertEqual(drop.dropAction(), Qt.DropAction.CopyAction)
                settings = load_config()
                self.assertTrue(settings.show_mascot and card._mascot.isVisible())
                self.assertNotEqual(settings.mascot_file, ":builtin:page")
                self.assertEqual((user_mascots_dir() / settings.mascot_file).read_bytes(), source.read_bytes())
                controller.menu.aboutToShow.emit()
                automatic = next(a for a in group.actions() if a.data() is None)
                self.assertTrue(automatic.isChecked())
                self.assertFalse(next(a for a in group.actions() if a.data() == ":builtin:page").isChecked())

                image.fill(QColor("red"))
                self.assertTrue(image.save(str(user_mascots_dir() / "idle.png")))
                automatic.trigger()
                self.assertIsNone(load_config().mascot_file)
                self.assertEqual(card._mascot._sprite.still.toImage().pixelColor(1, 1).name(), "#ff0000")

                next(a for a in group.actions() if a.data() == ":builtin:page").trigger()
                self.assertEqual(load_config().mascot_file, ":builtin:page")
                automatic.trigger()
                self.assertIsNone(load_config().mascot_file)
                self.assertEqual(card._mascot._sprite.still.toImage().pixelColor(1, 1).name(), "#ff0000")
            finally:
                controller.clock.stop()
                controller.menu.close()
                controller.tray.hide()
                card.close()
                controller.deleteLater()

    def test_custom_slots_and_chips_wrap_without_interpreting_markup(self):
        sentence = replace(
            self.sentence, template="😀 [A & B] can invite <i>questions</i> from [students].",
            topics=("学习", "校园", "A long topic with several words across a narrow display"),
        )
        panel = DetailsPanel()
        self.addCleanup(panel.close)
        panel.setFixedWidth(126)
        panel.set_sentence(sentence, THEMES["warm_paper"], SIZES["medium"], False, False)
        panel.fit_width(panel.width())
        panel.show()
        self.app.processEvents()
        paragraph = QuoteText()
        self.addCleanup(paragraph.close)
        paragraph.set_sentence(sentence, THEMES["warm_paper"], SIZES["medium"], False)
        paragraph.fit_width(126)
        self.assertEqual(paragraph.accessibleName(), sentence.template)
        encoded = sentence.template.encode("utf-16-le")
        slots = [encoded[2 * r.start:2 * (r.start + r.length)].decode("utf-16-le")
                 for r in paragraph._slot_ranges]
        self.assertEqual(slots, ["[A & B]", "[students]"])
        chips = [panel.flow.itemAt(i).widget() for i in range(panel.flow.count())]
        self.assertEqual(tuple(chip.accessibleName() for chip in chips), sentence.topics)
        self.assertGreater(chips[-1].y(), chips[0].y())
        for i, chip in enumerate(chips):
            self.assertTrue(panel.topics.rect().contains(chip.geometry()))
            for other in chips[:i]:
                self.assertFalse(chip.geometry().intersects(other.geometry()))

    def test_typewriter_reveals_words_without_reflowing_the_paragraph(self):
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QPixmap, QRegion
        from PySide6.QtWidgets import QWidget

        quote = QuoteText()
        self.addCleanup(quote.close)
        quote.set_sentence(replace(self.sentence, en="A calm mind can find better words.",
                                   highlights=("find better words",)), THEMES["sakura_academy"],
                           SIZES["medium"], False, template=False)
        quote.setFixedWidth(176)
        height = quote.fit_width(176)
        visible = []
        for fraction in (0.0, 0.48, 1.0):
            quote.set_typewriter_progress(fraction)
            canvas = QPixmap(quote.size())
            canvas.fill(Qt.GlobalColor.transparent)
            quote.render(canvas, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
            image = canvas.toImage()
            visible.append(sum(image.pixelColor(x, y).alpha() > 100
                               for y in range(image.height()) for x in range(image.width())))
            self.assertEqual(quote.height(), height)
        self.assertEqual(visible[0], 0)
        self.assertGreater(visible[1], 0)
        self.assertGreater(visible[2], visible[1])

    def test_active_mode_topic_translation_copy_and_position(self):
        from PySide6.QtTest import QTest

        config = Config(surface_style="card", show_mascot=False, typewriter_enabled=False)
        card = CardWidget(config)
        self.addCleanup(card.close)
        sentence = self.sentence
        card.set_sentence(sentence)
        card.show()
        card._set_expanded(True)
        card._animation.setCurrentTime(card._animation.duration())
        self.app.processEvents()
        self.assertEqual(card._english.accessibleName(), sentence.template)
        self.assertEqual(card._details.translation.accessibleName(), sentence.template_zh)
        self.assertEqual(card._position_strip.position, sentence.position)
        self.assertEqual(card._pattern.accessibleName(), sentence.pattern_name)
        self.assertEqual(card._details.score.accessibleName(), f"考场推荐 {sentence.score} 星")
        card._details.buttons[2].click()
        self.assertEqual(self.app.clipboard().text(), sentence.template)
        QTest.mouseClick(card._mode_buttons["example"], Qt.MouseButton.LeftButton)
        self.assertEqual(card._english.accessibleName(), sentence.examples[0].en)
        self.assertTrue(card._example_buttons[1].isVisible())
        QTest.mouseClick(card._example_buttons[1], Qt.MouseButton.LeftButton)
        self.assertEqual(card._english.accessibleName(), sentence.examples[1].en)
        self.assertEqual(card._details.translation.accessibleName(), sentence.examples[1].zh)
        card._details.buttons[2].click()
        self.assertEqual(self.app.clipboard().text(), sentence.examples[1].en)
        card._details.copy_full_action.trigger()
        for text in (sentence.template, sentence.tip, sentence.examples[0].en, sentence.examples[1].zh):
            self.assertIn(text, self.app.clipboard().text())
        self.assertEqual(card._entrance.duration(), 160)
        QTest.mouseClick(card._mode_buttons["template"], Qt.MouseButton.LeftButton)
        self.assertEqual(card._english.accessibleName(), sentence.template)
        self.assertFalse(card._example_buttons[0].isVisible())

    def test_recall_reveals_on_enter_or_button_and_rearms_on_next_or_collapse(self):
        from datetime import date
        from PySide6.QtTest import QTest

        config = Config(surface_style="card", show_mascot=False)
        card = CardWidget(config)
        self.addCleanup(card.close)
        card.set_sentence(self.sentence)
        card.show()
        card._set_expanded(True)
        card._animation.setCurrentTime(card._animation.duration())
        self.app.processEvents()
        studied = []
        card.study_completed.connect(studied.append)
        QTest.mouseMove(card._details.buttons[1])
        QTest.mouseClick(card._details.buttons[1], Qt.MouseButton.LeftButton)
        self.assertTrue(card.recall_enabled and card._masked())
        self.assertIn("〔…〕", card._english.accessibleName())
        QTest.mouseMove(card._mode_buttons["template"])
        self.assertFalse(studied, "Entering the header or dock must leave the answer hidden")
        QTest.mouseMove(card._english, card._english.rect().center())
        self.assertEqual(studied, [self.sentence.id])
        card._unmask.setCurrentTime(card._unmask.duration())
        self.assertEqual(card._english.accessibleName(), self.sentence.template)
        card.reveal_answer()
        self.assertEqual(len(studied), 1)
        another = replace(self.sentence, id="custom-next", position="ending")
        card.set_sentence(another)
        self.assertTrue(card.recall_enabled and card._masked())
        self.assertEqual(card._position_strip.position, "ending")
        QTest.mouseClick(card._reveal_button, Qt.MouseButton.LeftButton)
        self.assertEqual(studied, [self.sentence.id, another.id])
        config.record_study(another.id, date.today())
        card.refresh_study_progress()
        self.assertEqual(card._study_bar.accessibleName(), "连续 1 天 · 今日 1/5")
        card._set_expanded(False)
        self.assertTrue(card._masked())
        self.assertEqual(len(studied), 2)

    def test_masked_wrapped_glyphs_and_their_wallpaper_halo_are_really_hidden(self):
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QFont, QFontDatabase, QFontInfo, QFontMetricsF, QPixmap, QRegion
        from PySide6.QtWidgets import QWidget
        from src import reading

        texts = ("ALPHA BETA", "OMEGA ZETA")
        characters = set("".join(texts))
        fixed = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()
        candidates = [fixed, *(family for family in QFontDatabase.families()
                               if QFontDatabase.isFixedPitch(family))]
        family = None
        for candidate in dict.fromkeys(candidates):
            valid = True
            for weight in (QFont.Weight.Normal, QFont.Weight.DemiBold):
                font = QFont()
                font.setFamilies([candidate])
                font.setPixelSize(SIZES["medium"][0])
                font.setWeight(weight)
                info, metrics = QFontInfo(font), QFontMetricsF(font)
                advances = [metrics.horizontalAdvance(char) for char in characters]
                if (info.family().casefold() != candidate.casefold() or not info.fixedPitch()
                        or not all(metrics.inFont(char) for char in characters)
                        or min(advances) <= 0 or max(advances) - min(advances) > .01):
                    valid = False
                    break
            if valid:
                family = candidate
                break
        self.assertIsNotNone(family, "No usable fixed-pitch font for the masked text test")

        def render(text, fraction, floating):
            quote = QuoteText()
            with patch.object(reading, "MONO", [family]):
                quote.set_sentence(replace(self.sentence, template=text, highlights=(text,)),
                                   THEMES["cyber_hud"], SIZES["medium"], floating)
            quote.setFixedWidth(73)
            quote.fit_width(73)
            self.assertGreater(quote._layout.lineCount(), 1)
            lines = [(quote._layout.lineAt(i).textStart(), quote._layout.lineAt(i).textLength(),
                      quote._layout.lineAt(i).naturalTextWidth())
                     for i in range(quote._layout.lineCount())]
            quote.set_glass_progress(0. if floating else 1.)
            quote.set_answer_progress(fraction)
            canvas = QPixmap(quote.size())
            canvas.fill(Qt.GlobalColor.transparent)
            quote.render(canvas, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
            quote.close()
            return canvas.toImage(), lines

        # Monospaced glyphs of equal advance give the exact same *empty* note
        # even when wholly different answers occupy it, with no halo underneath.
        for floating in (False, True):
            with self.subTest(floating=floating):
                hidden, first_lines = render(texts[0], 0., floating)
                other_hidden, second_lines = render(texts[1], 0., floating)
                self.assertEqual(len(first_lines), len(second_lines))
                for first, second in zip(first_lines, second_lines):
                    self.assertEqual(first[:2], second[:2])
                    self.assertAlmostEqual(first[2], second[2], places=2)
                self.assertEqual(hidden, other_hidden)
                self.assertNotEqual(hidden, render(texts[0], .5, floating)[0])
                self.assertNotEqual(render(texts[0], 1., floating)[0], render(texts[1], 1., floating)[0])

    def test_goal_glow_also_works_with_the_mascot_hidden_on_a_floating_card(self):
        card = CardWidget(Config(surface_style="floating", show_mascot=False))
        self.addCleanup(card.close)
        card.set_sentence(self.sentence)
        card.show()
        self.app.processEvents()
        self.assertFalse(card._atmosphere.enabled)
        card.celebrate("goal")
        card._animation.setCurrentTime(70)
        self.assertTrue(card._atmosphere.goal)
        self.assertIsNotNone(card._atmosphere.burst_progress)
        card.hide()
        self.assertFalse(card._atmosphere.enabled)
        self.assertIsNone(card._atmosphere.burst_progress)

    def test_short_viewport_scrolls_to_dock_and_keeps_all_topics_reachable(self):
        from PySide6.QtCore import QRect
        from src.data_loader import Example

        class SmallScreen:
            def availableGeometry(self):
                return QRect(0, 0, 255, 306)

        config = Config(surface_style="card", show_mascot=False, font_size="large")
        topics = tuple(Example(f"范例 {i}", self.sentence.en, self.sentence.zh) for i in range(11))
        sentence = replace(self.sentence, examples=topics, tip=self.sentence.tip * 6)
        with patch.object(CardWidget, "_screen", return_value=SmallScreen()):
            card = CardWidget(config)
            self.addCleanup(card.close)
            card.set_sentence(sentence)
            card.show()
            card.set_view_mode("example")
            card._entrance.setCurrentTime(card._entrance.duration())
            card._set_expanded(True)
            card._animation.setCurrentTime(card._animation.duration())
            self.app.processEvents()
            self.assertTrue(card._expanded_scroll)
            self.assertLessEqual(card._content.width(), card._scroll.viewport().width())
            buttons = card._example_buttons
            self.assertGreater(buttons[-1].y(), buttons[0].y())
            for b in buttons:
                self.assertTrue(card._study_bar.rect().contains(b.geometry()))
            target = card._details.buttons[-1]
            card._scroll.ensureWidgetVisible(target, 0, 0)
            self.app.processEvents()
            self.assertGreater(card._scroll.verticalScrollBar().value(), 0)
            center = target.mapTo(card._scroll.viewport(), target.rect().center())
            self.assertTrue(card._scroll.viewport().rect().contains(center))

    def test_missing_monitor_restores_logical_size_after_a_dpi_change(self):
        # Each Qt process has a single platform integration. Use a fresh one to
        # give the offscreen plugin two monitors without changing the user's desktop.
        screens = [
            {"name": "Primary", "x": 0, "y": 0, "width": 1920, "height": 1080, "logicalDpi": 96},
            {"name": "Left", "x": -1600, "y": -120, "width": 1600, "height": 1000, "logicalDpi": 96},
        ]
        with TemporaryDirectory() as folder:
            (Path(folder) / "screens.json").write_text(json.dumps({"screens": screens}), encoding="utf-8")
            env = dict(os.environ, QT_QPA_PLATFORM="offscreen:configfile=screens.json",
                       QT_SCREEN_SCALE_FACTORS="Primary=2;Left=1.25", QT_SCALE_FACTOR="1")
            result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--mixed-dpi"],
                                    cwd=folder, env=env, capture_output=True, timeout=25)
        if result.returncode == 77:
            self.skipTest("This offscreen Qt plugin does not expose configured virtual monitors")
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))


def mixed_dpi_probe():
    from PySide6.QtCore import QPoint
    from PySide6.QtTest import QTest

    app = QApplication([])
    screens = {screen.name(): screen for screen in app.screens()}
    if not {"Primary", "Left"}.issubset(screens):
        return 77
    primary = app.primaryScreen()
    secondary = next(screen for screen in screens.values() if screen != primary)
    assert primary.devicePixelRatio() != secondary.devicePixelRatio()
    config = Config(surface_style="card")
    card = CardWidget(config)
    card.set_sentence(read_library(bundled_data_path(), builtin=True)[0])
    card.show()
    app.processEvents()
    config.position = (secondary.availableGeometry().topLeft() + QPoint(48, 48)).toTuple()
    card.restore_position()
    QTest.qWait(90)
    assert card.windowHandle().screen() == secondary
    config.position = (100_000, -100_000)
    card.restore_position()
    QTest.qWait(90)
    assert card.windowHandle().screen() == primary
    assert card.width() == card.windowHandle().width() == 416 + 2 * 14
    assert primary.availableGeometry().contains(card.frameGeometry())
    assert card._content.width() <= card._scroll.viewport().width()
    card.close()
    return 0


if __name__ == "__main__" and "--mixed-dpi" in sys.argv:
    sys.exit(mixed_dpi_probe())
