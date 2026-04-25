import sys
import ctypes
from ctypes import wintypes
from PySide6.QtWidgets import QApplication, QLabel, QWidget
from PySide6.QtCore import Qt

user32 = ctypes.windll.user32

def get_taskbar_handle():
    className = "Shell_TrayWnd"
    hwnd = user32.FindWindowW(className, None)
    return hwnd

class TaskbarOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.label = QLabel("Overlay", self)
        self.label.setStyleSheet("background-color: red; color: white; padding: 5px;")
        self.resize(100, 30)
        
        # Find taskbar
        self.taskbar_hwnd = get_taskbar_handle()
        if not self.taskbar_hwnd:
            print("Taskbar not found")
            return

        # Parent this window to the taskbar
        # We need the HWND of this widget. In PyQt6, we can get it via winId()
        self.my_hwnd = int(self.winId())
        
        # Set parent
        old_parent = user32.SetParent(self.my_hwnd, self.taskbar_hwnd)
        print(f"SetParent result (old parent): {old_parent}")
        if old_parent == 0:
             print(f"SetParent failed. Error: {ctypes.get_last_error()}")
        
        # Position it (e.g., left side)
        # We need to get taskbar rect to know where to put it
        rect = wintypes.RECT()
        user32.GetWindowRect(self.taskbar_hwnd, ctypes.byref(rect))
        
        # Move to 0,0 relative to parent (taskbar)
        self.move(0, 0)
        
        self.show()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    overlay = TaskbarOverlay()
    sys.exit(app.exec())
