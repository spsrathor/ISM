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

        self.user32.GetParent.argtypes = [wintypes.HWND]
        self.user32.GetParent.restype = wintypes.HWND

        self.user32.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
        self.user32.SetParent.restype = wintypes.HWND

        self._get_window_long = getattr(
            self.user32,
            "GetWindowLongPtrW",
            self.user32.GetWindowLongW,
        )
        self._set_window_long = getattr(
            self.user32,
            "SetWindowLongPtrW",
            self.user32.SetWindowLongW,
        )
        self._get_window_long.argtypes = [wintypes.HWND, ctypes.c_int]
        self._get_window_long.restype = ctypes.c_longlong
        self._set_window_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_longlong]
        self._set_window_long.restype = ctypes.c_longlong

        self._embedded = False
        self._taskbar_hwnd = 0

        self.keep_on_top_timer = QTimer(self)
        self.keep_on_top_timer.timeout.connect(self.enforce_position)
        self.keep_on_top_timer.start(1000)

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.lbl_down = QLabel("\u2193 0.0 KB/s")
        self.lbl_up = QLabel("\u2191 0.0 KB/s")

        self.lbl_down.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_up.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_down.setStyleSheet("color: #4CAF50; font-weight: bold;")
        self.lbl_up.setStyleSheet("color: #2196F3; font-weight: bold;")

        layout.addWidget(self.lbl_down)
        layout.addWidget(self.lbl_up)

        self.setLayout(layout)
        self.setFixedSize(160, 40)

    def attach_to_taskbar(self):
        self._try_embed_in_taskbar()
        self.enforce_position()
        self.show()

    def _try_embed_in_taskbar(self):
        taskbar_hwnd = self.user32.FindWindowW("Shell_TrayWnd", None)
        if not taskbar_hwnd:
            self._embedded = False
            self._taskbar_hwnd = 0
            return False

        hwnd = int(self.winId())
        if self._embedded and self.user32.GetParent(hwnd) == taskbar_hwnd:
            return True

        GWL_STYLE = -16
        WS_CHILD = 0x40000000
        WS_POPUP = 0x80000000

        style = self._get_window_long(hwnd, GWL_STYLE)
        self._set_window_long(hwnd, GWL_STYLE, (style | WS_CHILD) & ~WS_POPUP)

        self.user32.SetParent(hwnd, taskbar_hwnd)
        self._embedded = self.user32.GetParent(hwnd) == taskbar_hwnd
        self._taskbar_hwnd = taskbar_hwnd if self._embedded else 0
        return self._embedded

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

                tb_width = rect.right - rect.left
                tb_height = rect.bottom - rect.top
                if 0 < tb_height < 150 and tb_width > tb_height:
                    height = tb_height
                    if self._try_embed_in_taskbar():
                        target_x = 20
                        target_y = 0
                    else:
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

            HWND_TOP = 0
            HWND_TOPMOST = -1
            SWP_NOACTIVATE = 0x0010
            SWP_SHOWWINDOW = 0x0040

            success = self.user32.SetWindowPos(
                int(self.winId()),
                HWND_TOP if self._embedded else HWND_TOPMOST,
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
        self.lbl_down.setText(f"\u2193 {self.format_speed(down_speed)}")
        self.lbl_up.setText(f"\u2191 {self.format_speed(up_speed)}")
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
