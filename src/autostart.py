"""Manage this application's entry in the current Windows user's Run key."""

import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    import winreg
else:
    winreg = None


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "CET-Corner"


def startup_command() -> str:
    executable = Path(sys.executable)
    if getattr(sys, "frozen", False):
        arguments = [str(executable)]
    else:
        entry = Path(__file__).resolve().parents[1] / "main.py"
        arguments = [str(executable.with_name("pythonw.exe")), str(entry)]
    return subprocess.list2cmdline(arguments)


def is_enabled() -> bool:
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_QUERY_VALUE) as key:
            value, kind = winreg.QueryValueEx(key, VALUE_NAME)
    except FileNotFoundError:
        return False
    # The installed copy may have moved since the user enabled autostart.
    return kind in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) and isinstance(value, str) and bool(value.strip())


def set_enabled(enabled: bool) -> bool:
    if winreg is None:
        return False
    if enabled:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, startup_command())
    else:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, VALUE_NAME)
        except FileNotFoundError:
            pass
    return True
