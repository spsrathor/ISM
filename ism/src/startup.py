import winreg
import sys
import os
from pathlib import Path

class StartupManager:
    def __init__(self, app_name="InternetSpeedMeter"):
        self.app_name = app_name
        self.key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def is_set(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.key_path, 0, winreg.KEY_READ)
            winreg.QueryValueEx(key, self.app_name)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            return False
        except Exception as e:
            print(f"Error checking startup: {e}")
            return False

    def set_startup(self, enable=True):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.key_path, 0, winreg.KEY_ALL_ACCESS)
            if enable:
                # Use pythonw.exe to run without console window
                python_path = Path(sys.executable)
                python_exe = python_path.with_name("pythonw.exe")
                if not python_exe.exists():
                    python_exe = python_path
                
                # Assuming main.py is the entry point
                # We need the absolute path to the script
                # If running as a script, sys.argv[0] is the script path
                script_path = os.path.abspath(sys.argv[0])
                
                # Command: "path/to/pythonw.exe" "path/to/main.py"
                cmd = f'"{python_exe}" "{script_path}"'
                
                winreg.SetValueEx(key, self.app_name, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, self.app_name)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
            return True
        except Exception as e:
            print(f"Error setting startup: {e}")
            return False
