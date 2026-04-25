import ctypes
from ctypes import wintypes
import sys

user32 = ctypes.windll.user32

with open("g:\\internetspeedmeter\\taskbar_info.txt", "w") as f:
    def get_taskbar_handle():
        className = "Shell_TrayWnd"
        f.write(f"Looking for window with class: {className}\n")
        hwnd = user32.FindWindowW(className, None)
        return hwnd

    def print_window_info(hwnd):
        if not hwnd:
            f.write("Window not found\n")
            return
        
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        f.write(f"Handle: {hwnd}\n")
        f.write(f"Rect: ({rect.left}, {rect.top}) - ({rect.right}, {rect.bottom})\n")
        
        # Get class name
        buff = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, buff, 256)
        f.write(f"Class Name: {buff.value}\n")

    taskbar_hwnd = get_taskbar_handle()
    f.write("Taskbar Info:\n")
    print_window_info(taskbar_hwnd)

    # Check for secondary taskbars (multi-monitor)
    secondary_class = "Shell_SecondaryTrayWnd"
    sec_hwnd = user32.FindWindowW(secondary_class, None)
    if sec_hwnd:
        f.write("\nSecondary Taskbar Info:\n")
        print_window_info(sec_hwnd)

