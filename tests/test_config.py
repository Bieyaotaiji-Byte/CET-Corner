import json
import os
from datetime import date
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

# The pytest console launcher starts outside this uninstalled application's root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import autostart
from src.config import Config, load_config, save_config
from src.paths import bundled_data_path, user_data_dir


class ConfigTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "config.json"

    def test_first_start_and_corrupt_files_use_safe_defaults(self):
        self.assertEqual(load_config(self.path), Config())
        self.assertEqual(Config().window_mode, "desktop")
        self.assertFalse(Config().show_countdown)
        for content in (b"null", b"[1]", b"{", b"\xff"):
            with self.subTest(content=content):
                self.path.write_bytes(content)
                self.assertEqual(load_config(self.path), Config())

    def test_settings_survive_restart_including_secondary_monitor(self):
        config = Config(
            level="IELTS", category="环境政策", favorites_only=True,
            favorites=["example"], mastered=["old"], recent=["old", "example"],
            theme="warm_paper", opacity=75, font_size="large",
            window_mode="top", locked=True, position=(-840, 130),
            exam_date="2028-02-29", show_countdown=True,
        )
        with patch.dict(os.environ, {"APPDATA": str(self.root)}):
            save_config(config)
            self.assertEqual(load_config(), config)
            self.assertTrue((self.root / "CET-Corner" / "config.json").is_file())
            self.assertEqual(user_data_dir(), self.root / "CET-Corner")

    def test_study_days_deduplicate_across_restart_and_handle_midnight_and_gaps(self):
        first, second, third = date(2028, 2, 28), date(2028, 2, 29), date(2028, 3, 1)
        cfg = Config()
        self.assertTrue(cfg.record_study("pattern-a", first))
        self.assertFalse(cfg.record_study("pattern-a", first))
        save_config(cfg, self.path)
        cfg = load_config(self.path)
        self.assertEqual(cfg.streak_on(second), 1)
        self.assertFalse(cfg.record_study("pattern-a", first))
        for i in range(5):
            self.assertTrue(cfg.record_study(f"pattern-{i}", second))
        self.assertEqual((len(cfg.study_log[second.isoformat()]), cfg.streak_on(third)), (5, 2))
        self.assertFalse(cfg.record_study("pattern-4", second))
        self.assertEqual(cfg.streak_on(date(2028, 3, 2)), 0)
        self.assertTrue(cfg.record_study("pattern-a", date(2028, 3, 2)))
        self.assertEqual(cfg.streak_on(date(2028, 3, 2)), 1)

    def test_legacy_category_filter_and_bad_study_history(self):
        self.path.write_text(json.dumps({
            "category": "现象描述与图表", "favorites": ["saved"],
            "study_log": {"2028-02-30": ["bad"], "2028-02-28": ["a", "a", 8], "2028-03-01": True},
        }), encoding="utf-8")
        cfg = load_config(self.path)
        self.assertEqual((cfg.category, cfg.favorites), ("图画图表", ["saved"]))
        self.assertEqual(cfg.study_log, {"2028-02-28": ["a"]})

    def test_old_settings_and_unknown_surface_styles_open_in_floating_mode(self):
        legacy = {"theme": "warm_paper", "window_mode": "top", "favorites": ["saved"]}
        for extra in ({}, {"surface_style": None}, {"surface_style": "unrecognised"},
                      {"surface_style": ["card"]}):
            with self.subTest(extra=extra):
                self.path.write_text(json.dumps({**legacy, **extra}), encoding="utf-8")
                settings = load_config(self.path)
                self.assertEqual(settings.surface_style, "floating")
                self.assertEqual((settings.theme, settings.window_mode, settings.favorites),
                                 ("warm_paper", "top", ["saved"]))

    def test_each_surface_style_survives_a_restart(self):
        self.assertEqual(load_config(self.path).surface_style, "floating")
        for style in ("card", "floating"):
            with self.subTest(style=style):
                save_config(Config(surface_style=style, opacity=75, locked=True), self.path)
                saved = load_config(self.path)
                self.assertEqual((saved.surface_style, saved.opacity, saved.locked), (style, 75, True))

    def test_anime_themes_resolve_legacy_preferences_and_keep_learning_records(self):
        self.assertEqual(Config().theme, "sakura_academy")
        for old, new in (("dark_glass", "astral_night"), ("light_frost", "sakura_academy"),
                         ("warm_paper", "manga_pop"), ("terminal", "cyber_hud")):
            with self.subTest(old=old):
                self.path.write_text(json.dumps({"theme": old, "favorites": ["my-note"]}), encoding="utf-8")
                settings = load_config(self.path)
                self.assertEqual(settings.theme_key, new)
                self.assertEqual(settings.favorites, ["my-note"])
                settings.theme = new
                save_config(settings, self.path)
                self.assertEqual(load_config(self.path).theme, new)
        self.path.write_text('{"theme": "removed"}', encoding="utf-8")
        self.assertEqual(load_config(self.path).theme_key, "sakura_academy")

    def test_mascot_and_motion_preferences_round_trip_and_validate(self):
        initial = Config()
        self.assertTrue(initial.show_mascot and initial.particles_enabled and initial.typewriter_enabled)
        initial.show_mascot = initial.particles_enabled = initial.typewriter_enabled = False
        initial.mascot_file = "我的星灵.gif"
        save_config(initial, self.path)
        self.assertEqual(load_config(self.path), initial)
        for filename in ("../lost.png", "C:\\old\\face.gif", "notes.txt", [1]):
            with self.subTest(filename=filename):
                self.path.write_text(json.dumps({"mascot_file": filename, "show_mascot": "yes"}), encoding="utf-8")
                cfg = load_config(self.path)
                self.assertIsNone(cfg.mascot_file)
                self.assertTrue(cfg.show_mascot)

    def test_wrong_types_fall_back_independently(self):
        self.path.write_text(json.dumps({
            "window_mode": "top", "theme": {}, "font_size": 42, "category": [],
            "level": 4, "opacity": True, "locked": "yes", "position": [2**50, 9],
            "favorites": ["a", 9, "a", "", "b"], "recent": "ab", "mastered": {},
            "exam_date": "2027-02-29", "show_countdown": True,
        }), encoding="utf-8")
        self.assertEqual(load_config(self.path), Config(window_mode="top", favorites=["a", "b"]))

    def test_failed_replacement_keeps_previous_settings_and_cleans_tempfile(self):
        save_config(Config(theme="terminal"), self.path)
        with patch("os.replace", side_effect=PermissionError("busy")):
            with self.assertRaises(OSError):
                save_config(Config(), self.path)
        self.assertEqual(load_config(self.path).theme, "terminal")
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_invalid_unicode_escape_in_settings_allows_next_save(self):
        self.path.write_text(json.dumps({"category": "\ud800", "locked": True}), encoding="ascii")
        config = load_config(self.path)
        save_config(config, self.path)
        self.assertEqual(load_config(self.path), Config(locked=True))

    def test_bundled_path_in_source_and_frozen_modes(self):
        self.assertEqual(bundled_data_path(), Path(__file__).resolve().parents[1] / "data" / "sentences.json")
        with patch.object(sys, "_MEIPASS", str(self.root), create=True):
            self.assertEqual(bundled_data_path(), self.root / "data" / "sentences.json")

    def test_autostart_for_an_older_copy_can_be_seen_and_disabled(self):
        with patch.object(autostart, "winreg") as registry:
            registry.REG_SZ = 1
            registry.REG_EXPAND_SZ = 2
            registry.QueryValueEx.return_value = (r'"C:\Previous Install\CET-Corner.exe"', 1)
            self.assertTrue(autostart.is_enabled())
            self.assertTrue(autostart.set_enabled(False))
            registry.DeleteValue.assert_called_once_with(
                registry.OpenKey.return_value.__enter__.return_value, "CET-Corner")

    def test_font_sizes_leave_room_for_wrapped_notes_and_buttons(self):
        from PySide6.QtGui import QFontDatabase
        from PySide6.QtWidgets import QApplication, QPushButton, QWidget
        from src.data_loader import read_library
        from src.widget import CardWidget

        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            app = QApplication.instance() or QApplication([])
        fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        for name in ("msyh.ttc", "msyhbd.ttc", "georgia.ttf", "georgiab.ttf"):
            if (fonts / name).is_file():
                QFontDatabase.addApplicationFont(str(fonts / name))
        sentence = next(s for s in read_library(bundled_data_path(), builtin=True) if s.id == "cet4-open-005")
        for size in ("medium", "large", "small"):
            with self.subTest(size=size):
                card = CardWidget(Config(font_size=size))
                card.set_sentence(sentence)
                card.show()
                app.processEvents()
                card._set_expanded(True)
                card._animation.setCurrentTime(card._animation.duration())
                app.processEvents()
                buttons = card.findChildren(QPushButton)
                self.assertEqual(len(buttons), 5)
                for button in buttons:
                    self.assertTrue(button.isVisible())
                    self.assertGreaterEqual(button.height(), button.sizeHint().height())
                    self.assertGreaterEqual(button.width(), button.sizeHint().width())
                notes = buttons[0].parentWidget()
                blocks = sorted((w for w in notes.findChildren(QWidget)
                                 if w.parentWidget() is notes and not isinstance(w, QPushButton)),
                                key=lambda w: w.y())
                for above, below in zip(blocks, blocks[1:]):
                    self.assertLess(above.geometry().bottom(), below.geometry().top())
                card.close()
