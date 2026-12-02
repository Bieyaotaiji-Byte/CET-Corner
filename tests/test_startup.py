"""Cold-start regressions for freshly extracted Windows Qt libraries."""

import ctypes
import importlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@unittest.skipUnless(sys.platform == "win32", "Windows DLL sharing errors")
class FrozenStartupTests(unittest.TestCase):
    def test_locked_library_recovers_but_a_missing_dependency_is_reported(self):
        import main

        # CPython's extension loader often puts just the localized Win32
        # message, with no numeric winerror, in its ImportError.
        attempts = []
        def temporarily_locked(name):
            if name == "PySide6.QtGui":
                attempts.append(name)
                if len(attempts) == 1:
                    raise ImportError("DLL load failed: " + ctypes.FormatError(32).strip())
            return importlib.import_module(name)

        with patch.object(main, "import_module", side_effect=temporarily_locked):
            main._prepare_frozen_qt()
        self.assertEqual(len(attempts), 2)

        missing = ImportError("DLL load failed: " + ctypes.FormatError(126).strip())
        with patch.object(main, "import_module", side_effect=missing), patch.object(
            main.time, "sleep", side_effect=AssertionError("A missing library must fail immediately")
        ):
            with self.assertRaises(ImportError) as raised:
                main._prepare_frozen_qt()
        self.assertIs(raised.exception, missing)
