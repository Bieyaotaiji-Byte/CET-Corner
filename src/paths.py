"""Resolve bundled resources and writable user settings independently."""

import ntpath
import os
from pathlib import Path, PureWindowsPath
import re
import sys


def _resource_root() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))


def bundled_data_path() -> Path:
    return _resource_root() / "data" / "sentences.json"


def bundled_mascots_dir() -> Path:
    return _resource_root() / "assets" / "mascots"


def user_data_dir() -> Path:
    if appdata := os.environ.get("APPDATA"):
        return Path(appdata) / "CET-Corner"
    if os.name == "nt":
        return Path.home() / "AppData" / "Roaming" / "CET-Corner"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "CET-Corner"


def user_mascots_dir() -> Path:
    return user_data_dir() / "mascots"


def is_mascot_filename(value: object) -> bool:
    if not isinstance(value, str) or not value or re.search(r'[<>:"/\\|?*\x00-\x1f\ud800-\udfff]', value):
        return False
    path = PureWindowsPath(value)
    is_reserved = ntpath.isreserved(value) if hasattr(ntpath, "isreserved") else path.is_reserved()
    return path.name == value and not is_reserved and path.suffix.lower() in (".png", ".gif", ".webp")
