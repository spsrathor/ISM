import ctypes
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from .styles import OVERLAY_STYLE


class SpeedOverlay(QWidget):
    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self.init_ui()
        self.setStyleSheet(OVERLAY_STYLE)

        self.user32 = ctypes.windll.user32

        self.user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
        self.user32.FindWindowW.restype = wintypes.HWND

        self.user32.GetWindowRect.argtypes = [
            wintypes.HWND,
            ctypes.POINTER(wintypes.RECT),
        ]
        self.user32.GetWindowRect.restype = wintypes.BOOL

        self.user32.SetWindowPos.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        self.user32.SetWindowPos.restype = wintypes.BOOL

        self.keep_on_top_timer = QTimer(self)
        self.keep_on_top_timer.timeout.connect(self.enforce_position)
        self.keep_on_top_timer.start(1000)

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.lbl_down = QLabel("↓ 0.0 KB/s")
        self.lbl_up = QLabel("↑ 0.0 KB/s")

        self.lbl_down.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_up.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_down.setStyleSheet("color: #4CAF50; font-weight: bold;")
        self.lbl_up.setStyleSheet("color: #2196F3; font-weight: bold;")

        layout.addWidget(self.lbl_down)
        layout.addWidget(self.lbl_up)

        self.setLayout(layout)
        self.setFixedSize(160, 40)

    def attach_to_taskbar(self):
        self.enforce_position()
        self.show()

    def enforce_position(self):
        try:
            target_x = 0
            target_y = 0
            width = 160
            height = 40

            taskbar_hwnd = self.user32.FindWindowW("Shell_TrayWnd", None)
            valid_taskbar = False

            if taskbar_hwnd:
                rect = wintypes.RECT()
                self.user32.GetWindowRect(taskbar_hwnd, ctypes.byref(rect))

                tb_height = rect.bottom - rect.top
                if 0 < tb_height < 150:
                    height = tb_height
                    target_x = rect.left + 20
                    target_y = rect.top
                    valid_taskbar = True

            if not valid_taskbar:
                screen = QApplication.primaryScreen()
                if screen:
                    geo = screen.geometry()
                    avail = screen.availableGeometry()

                    taskbar_h = geo.height() - avail.height()
                    if taskbar_h > 0:
                        height = taskbar_h
                        target_y = geo.top() + geo.height() - height
                    else:
                        target_y = geo.top() + geo.height() - 40

                    target_x = geo.left() + 20

            HWND_TOPMOST = -1
            SWP_NOACTIVATE = 0x0010
            SWP_SHOWWINDOW = 0x0040

            success = self.user32.SetWindowPos(
                int(self.winId()),
                HWND_TOPMOST,
                int(target_x),
                int(target_y),
                int(width),
                int(height),
                SWP_NOACTIVATE | SWP_SHOWWINDOW,
            )
            if not success:
                print(f"SetWindowPos failed. Error: {ctypes.GetLastError()}")

        except Exception as e:
            print(f"Error enforcing position: {e}")

    def showEvent(self, event):
        self.enforce_position()
        super().showEvent(event)

    def update_stats(self, up_speed, down_speed, top_process, usage):
        self.lbl_down.setText(f"↓ {self.format_speed(down_speed)}")
        self.lbl_up.setText(f"↑ {self.format_speed(up_speed)}")
        self.setToolTip(f"Active: {top_process}")

    def format_speed(self, bytes_sec):
        if bytes_sec < 1024:
            return f"{bytes_sec:.1f} B/s"
        if bytes_sec < 1024 * 1024:
            return f"{bytes_sec / 1024:.1f} KB/s"
        return f"{bytes_sec / (1024 * 1024):.1f} MB/s"

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

    def mouseMoveEvent(self, event):
        pass

    def mouseReleaseEvent(self, event):
        pass
