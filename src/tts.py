"""Offline sentence reading with a private Windows speech process."""

import base64
import os
from pathlib import Path
import subprocess
import sys
import threading

from PySide6.QtCore import QObject, Qt, Signal, Slot


_SPEECH_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
try {
    $inputReader = [IO.StreamReader]::new([Console]::OpenStandardInput(), [Text.Encoding]::UTF8)
    $sentence = $inputReader.ReadToEnd()
    Add-Type -AssemblyName System.Speech
    $synth = [System.Speech.Synthesis.SpeechSynthesizer]::new()
    foreach ($voice in $synth.GetInstalledVoices()) {
        if ($voice.Enabled -and $voice.VoiceInfo.Culture.TwoLetterISOLanguageName -eq 'en') {
            try {
                $synth.SelectVoice($voice.VoiceInfo.Name)
                break
            } catch { continue }
        }
    }
    $synth.SetOutputToDefaultAudioDevice()
    $synth.Speak([string]$sentence)
} catch {
    exit 1
} finally {
    if ($synth) { $synth.Dispose() }
    if ($inputReader) { $inputReader.Dispose() }
}
"""

_HOST_ERROR = "无法启动系统朗读。请确认 Windows PowerShell 5.1 可用。"
_SPEECH_ERROR = "朗读失败。请检查音频输出设备，并在 Windows 设置中确认已安装语音包。"


def _speech_command() -> tuple[str, list[str]] | None:
    if sys.platform != "win32":
        return None
    system = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    host = system / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    script = base64.b64encode(_SPEECH_SCRIPT.encode("utf-16-le")).decode("ascii")
    return str(host), ["-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", script]


class _SpeechJob(QObject):
    finished = Signal(object, str)

    def __init__(self, command: tuple[str, list[str]], text: str):
        super().__init__()
        self.command = command
        self.text = text
        self._lock = threading.Lock()
        self._cancelled = False
        self._child: subprocess.Popen | None = None

    def cancel(self):
        # Creation, pipe I/O and waiting are never performed under this lock.
        with self._lock:
            self._cancelled = True
            child = self._child
        if child is not None:
            child.kill()

    def run(self):
        program, args = self.command
        try:
            child = subprocess.Popen(
                [program, *args], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
        except OSError:
            self.finished.emit(self, _HOST_ERROR)
            return

        message = ""
        try:
            with child:
                with self._lock:
                    self._child = child
                    cancelled = self._cancelled
                if cancelled:
                    # A stop during CreateProcess must never release text into the pipe.
                    child.kill()
                else:
                    child.communicate(self.text.encode("utf-8", errors="replace"))
                    if child.returncode:
                        message = _SPEECH_ERROR
        except OSError:
            message = _SPEECH_ERROR
        finally:
            with self._lock:
                self._child = None
        self.finished.emit(self, message)


class SpeechReader(QObject):
    """Own one active request, including the time its speech engine is starting."""

    speaking_changed = Signal(bool)
    failed = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._active: _SpeechJob | None = None
        self._running: _SpeechJob | None = None
        self._revision = 0
        self._closed = False

    @property
    def is_speaking(self) -> bool:
        return self._active is not None

    def speak(self, text: str) -> None:
        self._revision += 1
        revision = self._revision
        self._cancel_active()
        # A stop listener can synchronously replace, then even cancel, this request.
        if self._closed or self._revision != revision or not text.strip():
            return
        command = _speech_command()
        if command is None:
            self.failed.emit("离线朗读需要 Windows 系统语音。")
            return
        job = _SpeechJob(command, text)
        job.finished.connect(self._finished, Qt.ConnectionType.QueuedConnection)
        self._active = job
        self.speaking_changed.emit(True)
        self._start_pending()

    def _start_pending(self):
        # Rapid replacements retain only the latest sentence while the old child is reaped.
        if self._active is not None and self._running is None:
            self._running = self._active
            threading.Thread(target=self._running.run, name="CET speech", daemon=False).start()

    def stop(self) -> None:
        self._revision += 1
        self._cancel_active()

    def _cancel_active(self) -> None:
        job = self._active
        if job is None:
            return
        self._active = None
        job.cancel()
        self.speaking_changed.emit(False)

    def shutdown(self) -> None:
        self._closed = True
        self.stop()

    @Slot(object, str)
    def _finished(self, job: _SpeechJob, message: str) -> None:
        self._running = None
        if self._active is job:
            revision = self._revision
            self._active = None
            self.speaking_changed.emit(False)
            if message and not self._closed and revision == self._revision:
                self.failed.emit(message)
        self._start_pending()
