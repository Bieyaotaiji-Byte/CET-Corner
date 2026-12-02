"""Start the high-DPI desktop card or wake the copy already running."""

import os
import sys
import time
from hashlib import sha256
from importlib import import_module
from pathlib import Path


def _prepare_frozen_qt():
    """Allow short-lived sharing locks on newly extracted Qt DLLs to clear."""
    deadline = time.monotonic() + 8
    delay = .08
    for module in ("QtCore", "QtGui", "QtNetwork", "QtWidgets"):
        while True:
            try:
                import_module("PySide6." + module)
                break
            except (ImportError, OSError) as exc:
                code = getattr(exc, "winerror", None)
                if code is None:
                    # Extension imports can lose the numeric code while keeping
                    # the OS message in the current Windows display language.
                    from ctypes import FormatError
                    sharing = any(FormatError(err).strip() in str(exc) for err in (32, 33))
                else:
                    sharing = code in (32, 33)
                remaining = deadline - time.monotonic()
                if not sharing or remaining <= 0:
                    raise
                time.sleep(min(delay, remaining))
                delay = min(.64, delay * 2)


if sys.platform == "win32" and getattr(sys, "frozen", False):
    _prepare_frozen_qt()

from PySide6.QtCore import QObject, QLockFile, QStandardPaths, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMessageBox

from src.paths import user_data_dir


class InstanceGate(QObject):
    wake_requested = Signal()

    def __init__(self, data_dir: Path):
        super().__init__()
        identity = os.path.normcase(str(data_dir.resolve())).encode("utf-8")
        self.name = "CET-Corner-" + sha256(identity).hexdigest()[:24]
        temp = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.TempLocation))
        self.lock = QLockFile(str(temp / (self.name + ".lock")))
        self.lock.setStaleLockTime(0)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._accept)

    def acquire(self) -> bool:
        # Windows permits multiple listeners on a named pipe. Elect one owner
        # before binding, including when two processes start simultaneously.
        deadline = time.monotonic() + 8
        while True:
            if self.lock.tryLock(0):
                if sys.platform != "win32":
                    QLocalServer.removeServer(self.name)
                if self.server.listen(self.name):
                    return True
                self.lock.unlock()
                raise RuntimeError(f"无法建立本地唤醒通道。{self.server.errorString()}")
            if self.lock.error() != QLockFile.LockError.LockFailedError:
                raise RuntimeError("无法写入单实例锁，请检查临时目录的权限。")

            socket = QLocalSocket()
            socket.connectToServer(self.name)
            if socket.waitForConnected(150):
                # Connecting requests the wake. Keep the pipe open until the
                # owner has actually handled it, even during a slow first start.
                remaining_ms = max(1, int((deadline - time.monotonic()) * 1000))
                if not socket.bytesAvailable():
                    socket.waitForReadyRead(remaining_ms)
                if bytes(socket.read(1)) == b"1":
                    socket.disconnectFromServer()
                    return False
                socket.abort()
            if time.monotonic() >= deadline:
                raise RuntimeError("已有实例尚未响应。请稍后重试，或从系统托盘打开卡片。")
            time.sleep(0.05)

    def _accept(self):
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            socket.disconnected.connect(socket.deleteLater)
            self.wake_requested.emit()
            if socket.state() == QLocalSocket.LocalSocketState.ConnectedState:
                socket.write(b"1")
                socket.flush()
            else:
                socket.deleteLater()

    def close(self):
        self.server.close()
        if self.lock.isLocked():
            self.lock.unlock()


def main() -> int:
    # Qt 6 enables per-monitor DPI scaling by default. Preserve fractional scales.
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("CET-Corner")
    app.setApplicationDisplayName("CET-Corner · 四六级桌角金句")
    app.setQuitOnLastWindowClosed(False)
    gate = InstanceGate(user_data_dir())
    try:
        if not gate.acquire():
            return 0
        from src.tray import TrayController

        controller = TrayController(app)
        gate.wake_requested.connect(controller.show_card)
        return app.exec()
    except (OSError, RuntimeError) as exc:
        QMessageBox.critical(None, "CET-Corner 无法启动", str(exc))
        return 1
    finally:
        gate.close()


if __name__ == "__main__":
    sys.exit(main())
