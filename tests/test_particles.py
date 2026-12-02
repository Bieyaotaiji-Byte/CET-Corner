import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from src.config import THEME_ALIASES, THEME_KEYS
from src.particles import Atmosphere, card_path, paint_card
from src.themes import THEMES


def render(theme, scale, seconds=0., opacity=1., enabled=True, sentence=None, burst=None, goal=False):
    image = QImage(round(224 * scale), round(144 * scale), QImage.Format.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(scale)
    image.fill(Qt.GlobalColor.transparent)
    with QPainter(image) as painter:
        paint_card(painter, QRectF(12, 12, 200, 120), theme, opacity,
                   SimpleNamespace(enabled=enabled, seconds=seconds, burst_progress=burst, goal=goal),
                   sentence=sentence)
    return image


class ThemeSurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])

    def test_legacy_lookup_and_canonical_tray_choices(self):
        self.assertEqual(tuple(THEMES), THEME_KEYS)
        for alias, key in THEME_ALIASES.items():
            self.assertIs(THEMES.get(alias), THEMES[key])

    def test_motifs_animate_only_in_the_three_motion_themes(self):
        for theme in THEMES.values():
            with self.subTest(theme=theme.key):
                first = render(theme, 1.)
                self.assertEqual(first, render(theme, 1.))
                self.assertEqual(first == render(theme, 1., 3.), theme.key == "manga_pop")

    def test_atmosphere_switch_removes_the_optional_layer_for_every_theme(self):
        for theme in THEMES.values():
            with self.subTest(theme=theme.key):
                quiet = render(theme, 1., enabled=False)
                self.assertEqual(quiet, render(theme, 1., 3., enabled=False))
                self.assertNotEqual(quiet, render(theme, 1., enabled=True))

    def test_shadow_bounds_chamfers_and_print_border_at_fractional_scales(self):
        for scale in (1.25, 1.5, 2.):
            for theme in THEMES.values():
                with self.subTest(theme=theme.key, scale=scale):
                    image = render(theme, scale, opacity=.75)

                    def pixel(x, y):
                        return image.pixelColor(int(x * scale), int(y * scale))

                    self.assertGreater(pixel(40, 60).alpha(), 160)
                    for x, y in ((0, 0), (10, 4), (216, 141), (223, 76)):
                        self.assertEqual(pixel(x, y).alpha(), 0)
                    if theme.key == "cyber_hud":
                        self.assertEqual(pixel(12, 12).alpha(), 0)
                        self.assertGreater(pixel(20, 20).alpha(), 170)
                    elif theme.key == "manga_pop":
                        self.assertEqual(pixel(13, 60).name().upper(), theme.border)
                        self.assertEqual(pixel(214, 60).alpha(), 255)
            blank = render(THEMES["cyber_hud"], scale, opacity=0.)
            self.assertEqual(blank.pixelColor(blank.width() // 2, blank.height() // 2).alpha(), 0)

    def test_timer_stops_with_hidden_surface_disabled_effects_and_static_manga(self):
        atmosphere = Atmosphere()
        self.addCleanup(atmosphere.deleteLater)
        for key in THEME_KEYS:
            atmosphere.set_active(THEMES[key], True)
            self.assertEqual(atmosphere._timer.isActive(), key != "manga_pop")
            self.assertEqual(atmosphere._timer.interval(), 34)
            atmosphere.set_active(THEMES[key], False)
            self.assertFalse(atmosphere._timer.isActive())
        atmosphere.set_active(None, True)
        self.assertFalse(atmosphere._timer.isActive())

    def test_hud_outline_is_asymmetric_and_serial_changes_with_sentence(self):
        theme = THEMES["cyber_hud"]
        path = card_path(QRectF(0,0,200,120),theme)
        self.assertTrue(path.contains(QPointF(4,114)))
        self.assertFalse(path.contains(QPointF(196,114)))
        first = render(theme,2.,sentence=SimpleNamespace(id="cet6-open-001"))
        other = render(theme,2.,sentence=SimpleNamespace(id="cet4-impact-012"))
        self.assertNotEqual(first,other)
        self.assertEqual(first.copy(0,0,448,220),other.copy(0,0,448,220))

    def test_celebrations_show_on_static_manga_and_stop_without_a_permanent_timer(self):
        from PySide6.QtTest import QTest
        theme = THEMES["manga_pop"]
        atmosphere = Atmosphere()
        self.addCleanup(atmosphere.deleteLater)
        atmosphere.celebrate()
        self.assertFalse(atmosphere._timer.isActive())
        atmosphere.set_active(theme, True)
        atmosphere.celebrate(goal=True)
        self.assertTrue(atmosphere._timer.isActive())
        QTest.qWait(940)
        self.assertFalse(atmosphere._timer.isActive())
        self.assertIsNone(atmosphere.burst_progress)
        atmosphere.celebrate(goal=False)
        atmosphere.set_active(theme,False)
        self.assertIsNone(atmosphere.burst_progress)
        self.assertFalse(atmosphere._timer.isActive())
        small = render(theme,1.,burst=.35)
        self.assertNotEqual(small,render(theme,1.))
        self.assertNotEqual(small,render(theme,1.,burst=.35,goal=True))
