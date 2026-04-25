import sys
import os
import logging
from pathlib import Path

# Set working directory to script directory to ensure imports and relative paths work
os.chdir(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ICON_PATH = PROJECT_ROOT / "icon.png"
LOG_DIR = Path(os.environ.get("LOCALAPPDATA", PROJECT_ROOT)) / "InternetSpeedMeter"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Setup logging
logging.basicConfig(
    filename=LOG_DIR / "internet_speed_meter.log",
    level=logging.DEBUG, 
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logging.info("Application starting...")

try:
    from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
    from PySide6.QtGui import QAction, QIcon
    from monitor import NetworkStats
    from ui.overlay import SpeedOverlay
    from ui.dashboard import Dashboard
    from startup import StartupManager
except Exception as e:
    logging.critical(f"Import failed: {e}")
    sys.exit(1)

def main():
    logging.info("Initializing QApplication...")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app_icon = QIcon(str(ICON_PATH)) if ICON_PATH.exists() else QIcon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)
    
    # Initialize components
    print("Initializing monitor...")
    monitor = NetworkStats()
    print("Initializing overlay...")
    overlay = SpeedOverlay()
    print("Initializing dashboard...")
    dashboard = Dashboard(monitor)
    if not app_icon.isNull():
        dashboard.setWindowIcon(app_icon)
    
    # Connect signals
    monitor.stats_updated.connect(overlay.update_stats)
    monitor.stats_updated.connect(dashboard.update_stats)

    def shutdown():
        logging.info("Application shutting down...")
        dashboard.stop()
        monitor.stop_monitoring()
    
    def show_dashboard():
        try:
            dashboard.show()
            dashboard.raise_()
            dashboard.activateWindow()
            dashboard.refresh_data()
        except Exception as e:
            print(f"Error showing dashboard: {e}")
            import traceback
            traceback.print_exc()
            
    overlay.clicked.connect(show_dashboard)
    
    # System Tray
    print("Setting up tray...")
    tray_icon = QSystemTrayIcon(app_icon, app)
    tray_menu = QMenu()
    
    # Startup Manager
    startup_manager = StartupManager()
    
    action_dashboard = QAction("Show Dashboard", app)
    action_dashboard.triggered.connect(show_dashboard)
    tray_menu.addAction(action_dashboard)
    
    action_overlay = QAction("Show Overlay", app)
    action_overlay.triggered.connect(lambda: (overlay.show(), overlay.raise_()))
    tray_menu.addAction(action_overlay)
    
    tray_menu.addSeparator()
    
    action_startup = QAction("Run on Startup", app)
    action_startup.setCheckable(True)
    action_startup.setChecked(startup_manager.is_set())
    action_startup.triggered.connect(lambda checked: startup_manager.set_startup(checked))
    tray_menu.addAction(action_startup)
    
    tray_menu.addSeparator()
    
    action_exit = QAction("Exit", app)
    action_exit.triggered.connect(app.quit)
    tray_menu.addAction(action_exit)
    
    tray_icon.setContextMenu(tray_menu)
    tray_icon.activated.connect(
        lambda reason: show_dashboard()
        if reason
        in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        )
        else None
    )
    tray_icon.show()
    app.aboutToQuit.connect(shutdown)
    
    # Start
    print("Starting monitor...")
    monitor.start_monitoring()
    print("Showing overlay...")
    overlay.attach_to_taskbar()
    
    print("Entering event loop...")
    try:
        sys.exit(app.exec())
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Critical Error: {e}")
        import traceback
        traceback.print_exc()
