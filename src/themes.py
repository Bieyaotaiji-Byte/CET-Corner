"""Palette roles shared by the painted card, study controls and system tray menu."""

from collections.abc import Mapping
from dataclasses import dataclass

from .config import THEME_ALIASES


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    surface: str
    surface_end: str
    glow: str
    rim: str
    shadow: str
    border: str
    text: str
    muted: str
    accent: str
    highlight: str
    tint: str
    rule: str
    button: str
    callout: str
    chip: str
    menu: str
    secondary: str
    marker: str
    slot: str


_PALETTES = (
    Theme(
        key="sakura_academy", name="樱花学院",
        surface="#FFF9FC", surface_end="#EFF8FF", glow="#E8B7D3",
        rim="#FFFFFF", shadow="#526185", border="#C1CADD",
        text="#28364D", muted="#526079", accent="#9B3B69", highlight="#923258",
        tint="#F9E4ED", rule="#CFD9E7", button="#E3EAF5",
        callout="#EFF4FB", chip="#E6EEF9", menu="#FAF9FF",
        secondary="#65A8CB", marker="#F9DDE9", slot="#315E81",
    ),
    Theme(
        key="astral_night", name="星穹夜语",
        surface="#202443", surface_end="#291E39", glow="#665693",
        rim="#AC9AC3", shadow="#0A0819", border="#6A617F",
        text="#F5F0F8", muted="#CBC2D8", accent="#F0CF95", highlight="#FFE3A9",
        tint="#463C49", rule="#50465F", button="#403956",
        callout="#302E4B", chip="#3B344E", menu="#27253D",
        secondary="#7CDAE7", marker="#51404A", slot="#9CE6EE",
    ),
    Theme(
        key="manga_pop", name="漫画分镜",
        surface="#FFFBEF", surface_end="#FCF4DE", glow="#FFF3A5",
        rim="#FFFDF3", shadow="#231F29", border="#231F29",
        text="#28222B", muted="#625461", accent="#9F1955", highlight="#8A1249",
        tint="#F9DDDD", rule="#C1AC9C", button="#FFE389",
        callout="#FFF1C5", chip="#F9E5CB", menu="#FFF9EA",
        secondary="#FFD651", marker="#FFE17B", slot="#861747",
    ),
    Theme(
        key="cyber_hud", name="赛博机能",
        surface="#18252C", surface_end="#101A22", glow="#315862",
        rim="#73E4E1", shadow="#080E14", border="#50777F",
        text="#E8F4F2", muted="#ACC3C5", accent="#69E8DE", highlight="#8FF9E9",
        tint="#183D41", rule="#34525A", button="#254048",
        callout="#1C3039", chip="#263B41", menu="#182830",
        secondary="#FFC571", marker="#21464A", slot="#FFD296",
    ),
)


class _ThemeRegistry(Mapping):
    def __init__(self):
        self._themes = {theme.key: theme for theme in _PALETTES}

    def __getitem__(self, key):
        return self._themes[THEME_ALIASES.get(key, key)]

    def __iter__(self):
        return iter(self._themes)

    def __len__(self):
        return len(self._themes)


THEMES = _ThemeRegistry()

# English, body and control sizes in device-independent pixels.
SIZES = {"small": (16, 13, 11), "medium": (19, 14, 12), "large": (22, 15, 13)}


def card_stylesheet(theme: Theme, opacity: int, control_size: int) -> str:
    """Opacity belongs to the painted surface. Text and controls keep their own ink."""
    r, g, b = bytes.fromhex(theme.accent[1:])
    accent_rgb = f"{r},{g},{b}"
    angular = theme.key in ("manga_pop", "cyber_hud")
    radius = 3 if angular else 7
    next_border = theme.border if theme.key == "manga_pop" else f"rgba({accent_rgb},88)"
    next_fill = theme.secondary if theme.key == "manga_pop" else theme.tint
    return f"""
        QWidget {{ color: {theme.text}; font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
                   font-size: {control_size}px; }}
        QFrame#card, QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget {{
            border: none; background: transparent;
        }}
        QLabel#badge {{
            color: {theme.accent}; background: {theme.tint}; border-radius: {radius}px;
            padding: 2px 7px; font-weight: 600;
        }}
        QLabel#category, QLabel#countdown, QLabel#heading {{ color: {theme.muted}; background: transparent; }}
        QLabel#heading {{ font-weight: 600; }}
        QFrame#rule {{ border: none; background: {theme.rule}; }}
        QPushButton, QToolButton#headerAction {{
            color: {theme.muted}; background: transparent; border: 1px solid transparent;
            border-radius: {radius}px; padding: 0;
        }}
        QPushButton:hover, QToolButton#headerAction:hover {{
            color: {theme.text}; background: {theme.button};
        }}
        QPushButton:checked, QPushButton:pressed, QToolButton#headerAction:checked,
        QToolButton#headerAction:pressed {{ color: {theme.accent}; background: {theme.tint}; }}
        QPushButton:focus, QToolButton#headerAction:focus {{ border-color: {theme.accent}; }}
        QPushButton#next {{
            color: {theme.accent}; background: {next_fill}; border: 1px solid {next_border};
            border-radius: {radius if angular else 14}px;
            font-weight: 600; padding: 0;
        }}
        QPushButton#next:hover {{ background: {theme.button}; border-color: {theme.accent}; }}
        QPushButton#next:pressed {{ background: {theme.marker}; }}
        QPushButton#next:focus {{ border-color: {theme.accent}; }}
        QLabel#toast {{
            color: {theme.text}; background: {theme.menu}; border: 1px solid {theme.border};
            border-radius: {radius}px; padding: 4px 9px;
        }}
        QScrollBar:vertical {{ border: none; background: transparent; width: 5px; margin: 0; }}
        QScrollBar::handle:vertical {{ background: {theme.border}; border-radius: 2px; min-height: 20px; }}
        QScrollBar::handle:vertical:hover {{ background: {theme.muted}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    """


def menu_stylesheet(theme: Theme) -> str:
    angular = theme.key in ("manga_pop", "cyber_hud")
    return f"""
        QMenu {{
            color: {theme.text}; background: {theme.menu};
            border: {2 if theme.key == "manga_pop" else 1}px solid {theme.border};
            border-radius: {3 if angular else 11}px; padding: 5px;
            font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; font-size: 13px;
        }}
        QMenu::item {{ padding: 7px 29px 7px 25px; margin: 1px 2px; border-radius: {2 if angular else 6}px; }}
        QMenu::item:selected {{ color: {theme.text}; background: {theme.button}; }}
        QMenu::item:disabled {{ color: {theme.muted}; }}
        QMenu::separator {{ height: 1px; background: {theme.rule}; margin: 4px 9px; }}
        QMenu::indicator:exclusive {{
            width: 8px; height: 8px; margin-left: 5px;
            border: 1px solid {theme.border}; border-radius: {1 if angular else 5}px; background: transparent;
        }}
        QMenu::indicator:exclusive:checked {{ background: {theme.accent}; border-color: {theme.accent}; }}
    """
