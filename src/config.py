"""Persist preferences and learning history in the current user's profile."""

from dataclasses import asdict, dataclass, field
from datetime import date
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import is_nonempty_text
from .categories import category_name
from .paths import is_mascot_filename, user_data_dir


DEFAULT_THEME = "sakura_academy"
BUILTIN_MASCOTS = {":builtin:page": "page", ":builtin:inkdrop": "inkdrop"}
DAILY_GOAL = 5
THEME_KEYS = ("sakura_academy", "astral_night", "manga_pop", "cyber_hud")
THEME_ALIASES = {
    "light_frost": "sakura_academy",
    "dark_glass": "astral_night",
    "warm_paper": "manga_pop",
    "terminal": "cyber_hud",
}


def resolve_theme_key(value: object) -> str:
    if not isinstance(value, str):
        return DEFAULT_THEME
    return value if value in THEME_KEYS else THEME_ALIASES.get(value, DEFAULT_THEME)


@dataclass
class Config:
    level: str | None = None
    category: str | None = None
    favorites_only: bool = False
    favorites: list[str] = field(default_factory=list)
    mastered: list[str] = field(default_factory=list)
    recent: list[str] = field(default_factory=list)  # Least recently shown first.
    theme: str = DEFAULT_THEME
    opacity: int = 90
    font_size: str = "medium"
    window_mode: str = "desktop"
    locked: bool = False
    position: tuple[int, int] | None = None
    exam_date: str | None = None
    show_countdown: bool = False
    surface_style: str = "floating"
    show_mascot: bool = True
    typewriter_enabled: bool = True
    particles_enabled: bool = True
    mascot_file: str | None = None
    study_log: dict[str, list[str]] = field(default_factory=dict)

    @property
    def daily_ids(self) -> list[str]:
        return self.study_log.get(date.today().isoformat(), [])

    @property
    def streak(self) -> int:
        return self.streak_on(date.today())

    def streak_on(self, day: date) -> int:
        # Yesterday's run is still live until the current day ends.
        cursor = day.toordinal()
        if not self.study_log.get(day.isoformat()):
            cursor -= 1
        length = 0
        while cursor > 0 and self.study_log.get(date.fromordinal(cursor).isoformat()):
            length += 1
            cursor -= 1
        return length

    def record_study(self, sentence_id: str, day: date) -> bool:
        if not is_nonempty_text(sentence_id):
            return False
        bucket = self.study_log.setdefault(day.isoformat(), [])
        if sentence_id in bucket:
            return False
        bucket.append(sentence_id)
        return True

    @property
    def theme_key(self) -> str:
        """Resolve old saved preferences without changing their public string value."""
        return resolve_theme_key(self.theme)


def load_config(path: Path | None = None) -> Config:
    path = Path(path) if path is not None else user_data_dir() / "config.json"
    config = Config()
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        return config
    if not isinstance(data, dict):
        return config

    for name, choices in {
        "theme": (*THEME_KEYS, *THEME_ALIASES),
        "font_size": ("small", "medium", "large"),
        "window_mode": ("desktop", "top"),
        "surface_style": ("floating", "card"),
    }.items():
        if data.get(name) in choices:
            setattr(config, name, data[name])
    opacity = data.get("opacity")
    if type(opacity) is int and opacity in (60, 75, 90, 100):
        config.opacity = opacity
    for name in ("locked", "favorites_only", "show_mascot", "typewriter_enabled", "particles_enabled"):
        if isinstance(data.get(name), bool):
            setattr(config, name, data[name])
    selected = data.get("mascot_file")
    if is_mascot_filename(selected) or (isinstance(selected, str) and selected in BUILTIN_MASCOTS):
        config.mascot_file = selected
    for name in ("level", "category"):
        value = data.get(name)
        if is_nonempty_text(value):
            setattr(config, name, category_name(value) if name == "category" else value)
    for name in ("favorites", "mastered", "recent"):
        value = data.get(name)
        if isinstance(value, list):
            ids = [item for item in value if is_nonempty_text(item)]
            # Old files may contain repeats. The final occurrence is the latest view.
            if name == "recent":
                unique = list(reversed(dict.fromkeys(reversed(ids))))
            else:
                unique = list(dict.fromkeys(ids))
            setattr(config, name, unique)

    history = data.get("study_log")
    if isinstance(history, dict):
        for key, ids in history.items():
            try:
                valid_day = date.fromisoformat(key).isoformat() == key
            except (TypeError, ValueError):
                continue
            if valid_day and isinstance(ids, list):
                unique = list(dict.fromkeys(s for s in ids if is_nonempty_text(s)))
                if unique:
                    config.study_log[key] = unique

    pos = data.get("position")
    if isinstance(pos, list) and len(pos) == 2 and all(
        type(n) is int and -(2**31) <= n < 2**31 for n in pos
    ):
        config.position = (pos[0], pos[1])
    exam = data.get("exam_date")
    if isinstance(exam, str):
        try:
            if date.fromisoformat(exam).isoformat() == exam:
                config.exam_date = exam
                config.show_countdown = data.get("show_countdown") is True
        except ValueError:
            pass
    return config


def save_config(config: Config, path: Path | None = None) -> None:
    """Atomically replace the current settings. Propagate storage errors to the UI."""
    path = Path(path) if path is not None else user_data_dir() / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as file:
            temporary = Path(file.name)
            json.dump(asdict(config), file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
