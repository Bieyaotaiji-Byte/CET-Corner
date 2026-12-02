import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import QApplication

from src import tts


class SpeechReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.reader = tts.SpeechReader()
        self.addCleanup(self.reader.shutdown)
        self.states = []
        self.errors = []
        self.reader.speaking_changed.connect(self.states.append)
        self.reader.failed.connect(self.errors.append)

    def wait_until(self, condition):
        deadline = time.monotonic() + 5
        while not condition() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(condition())

    def helper(self, script, *args):
        return patch.object(tts, "_speech_command",
                            return_value=(sys.executable, ["-c", script, *map(str, args)]))

    def test_text_arrives_intact_over_stdin_and_finishes_on_gui_thread(self):
        text = 'Today’s "quote"\n$(echo hello) <speak>中文</speak> 🎧'
        callback_threads = []
        self.reader.speaking_changed.connect(lambda _: callback_threads.append(QThread.currentThread()))
        with TemporaryDirectory() as folder:
            output = Path(folder) / "received"
            script = "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())"
            with self.helper(script, output):
                self.reader.speak(text)
                self.assertTrue(self.reader.is_speaking)
                self.wait_until(lambda: not self.reader.is_speaking)
            self.assertEqual(output.read_bytes(), text.encode("utf-8"))
        self.assertEqual(self.states, [True, False])
        self.assertEqual(callback_threads, [self.app.thread(), self.app.thread()])
        self.assertEqual(self.errors, [])

    def test_stop_during_startup_and_restart_ignore_old_completion(self):
        with self.helper("import time; time.sleep(0.3)"):
            self.reader.speak("first")
            self.reader.stop()
            self.reader.stop()
            self.assertFalse(self.reader.is_speaking)
            self.reader.speak("second")
            self.assertTrue(self.reader.is_speaking)
            self.wait_until(lambda: not self.reader.is_speaking)
        self.assertEqual(self.states, [True, False, True, False])
        self.assertEqual(self.errors, [])

    def test_gui_keeps_processing_and_stop_suppresses_text_during_slow_launch(self):
        real_popen = subprocess.Popen
        launched = threading.Event()
        release = threading.Event()
        stalled_gui = threading.Event()
        children = []
        heartbeat = []

        def slow_launch(*args, **kwargs):
            child = real_popen(*args, **kwargs)
            children.append(child)
            launched.set()
            if not release.wait(3):
                stalled_gui.set()
            return child

        def on_heartbeat():
            heartbeat.append(self.reader.is_speaking)
            self.reader.stop()

        with TemporaryDirectory() as folder:
            output = Path(folder) / "received"
            script = ("import pathlib,sys; data=sys.stdin.buffer.read(); "
                      "data and pathlib.Path(sys.argv[1]).write_bytes(data)")
            with self.helper(script, output), patch("subprocess.Popen", side_effect=slow_launch):
                try:
                    self.reader.speak("cancel before sending this")
                    self.wait_until(launched.is_set)
                    QTimer.singleShot(0, on_heartbeat)
                    self.wait_until(lambda: bool(heartbeat))
                    self.assertEqual(heartbeat, [True])
                    self.assertFalse(self.reader.is_speaking)
                    self.assertFalse(stalled_gui.is_set())
                finally:
                    release.set()
                self.wait_until(lambda: children[0].returncode is not None)
            self.assertFalse(output.exists())
        self.assertEqual(self.states, [True, False])
        self.assertEqual(self.errors, [])

    def test_request_from_stop_callback_supersedes_the_interrupted_replacement(self):
        with TemporaryDirectory() as folder:
            script = ("import pathlib,sys,time; text=sys.stdin.buffer.read().decode(); "
                      "pathlib.Path(sys.argv[1],text).touch(); time.sleep(.15)")
            def replace_on_stop(active):
                if not active:
                    self.reader.speaking_changed.disconnect(replace_on_stop)
                    self.reader.speak("latest")

            with self.helper(script, folder):
                self.reader.speak("initial")
                self.reader.speaking_changed.connect(replace_on_stop)
                self.reader.speak("superseded")
                self.wait_until(lambda: not self.reader.is_speaking)
            self.assertTrue((Path(folder) / "latest").exists())
            self.assertFalse((Path(folder) / "superseded").exists())

    def test_stop_listener_can_cancel_an_incoming_replacement(self):
        def cancel_replacement(active):
            if not active:
                self.reader.stop()

        with self.helper("import sys; sys.stdin.buffer.read()"):
            self.reader.speak("first")
            self.reader.speaking_changed.connect(cancel_replacement)
            self.reader.speak("second")
            self.assertFalse(self.reader.is_speaking)
            self.assertEqual(self.states, [True, False])

    def test_shutdown_cancels_a_running_child_and_disables_future_requests(self):
        with TemporaryDirectory() as folder:
            ready = Path(folder) / "ready"
            completed = Path(folder) / "completed"
            script = (
                "import pathlib,sys,time\n"
                "pathlib.Path(sys.argv[1]).touch()\n"
                "time.sleep(0.3)\n"
                "pathlib.Path(sys.argv[2]).touch()"
            )
            with self.helper(script, ready, completed):
                self.reader.speak("first")
                self.wait_until(ready.exists)
                self.reader.shutdown()
                self.reader.speak("another")
                self.assertFalse(self.reader.is_speaking)
                deadline = time.monotonic() + 0.45
                self.wait_until(lambda: time.monotonic() >= deadline)
                self.assertFalse(completed.exists())
        self.assertEqual(self.states, [True, False])
        self.assertEqual(self.errors, [])

    def test_unavailable_host_and_synthesis_failure_each_report_once(self):
        for command, advice in [
            (("missing-cet-corner-tts-host", []), "PowerShell"),
            ((sys.executable, ["-c", "raise SystemExit(1)"]), "语音"),
        ]:
            with self.subTest(command=command), patch.object(tts, "_speech_command", return_value=command):
                self.reader.speak("hello")
                self.wait_until(lambda: not self.reader.is_speaking)
                self.assertEqual(len(self.errors), 1)
                self.assertIn(advice, self.errors.pop())

    def test_unsupported_platform_remains_idle_and_explains_requirement(self):
        with patch.object(sys, "platform", "linux"):
            self.reader.speak("hello")
        self.assertFalse(self.reader.is_speaking)
        self.assertEqual(self.states, [])
        self.assertEqual(len(self.errors), 1)
        self.assertIn("Windows", self.errors[0])
