from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QTableWidget, 
                             QTableWidgetItem, QLabel, QHeaderView)
from PySide6.QtCore import Qt, QTimer, QThread, Signal
from .styles import DASHBOARD_STYLE

class DataLoader(QThread):
    data_loaded = Signal(list)

    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor

    def run(self):
        try:
            data = self.monitor.get_active_processes()
            self.data_loaded.emit(data)
        except Exception as e:
            print(f"Error loading data: {e}")

class Dashboard(QMainWindow):
    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor
        self.setWindowTitle("Network Dashboard")
        self.resize(600, 400)
        self.setStyleSheet(DASHBOARD_STYLE)
        
        self.init_ui()
        
        self.loader = DataLoader(self.monitor)
        self.loader.data_loaded.connect(self.update_table)
        
        # Update table every 2 seconds when visible
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start(2000)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        self.lbl_title = QLabel("Active Connections")
        self.lbl_title.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(self.lbl_title)
        
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Process", "PID", "Status", "Remote Address"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)

    def refresh_data(self):
        if not self.isVisible():
            return
        
        if not self.loader.isRunning():
            self.loader.start()

    def update_table(self, processes):
        try:
            self.table.setRowCount(len(processes))
            
            for row, proc in enumerate(processes):
                self.table.setItem(row, 0, QTableWidgetItem(str(proc['name'])))
                self.table.setItem(row, 1, QTableWidgetItem(str(proc['pid'])))
                self.table.setItem(row, 2, QTableWidgetItem(str(proc['status'])))
                
                raddr = proc['raddr']
                if raddr:
                    # Handle both named tuple and regular tuple/list
                    ip = getattr(raddr, 'ip', raddr[0] if len(raddr) > 0 else '?')
                    port = getattr(raddr, 'port', raddr[1] if len(raddr) > 1 else '?')
                    raddr_str = f"{ip}:{port}"
                else:
                    raddr_str = "N/A"
                    
                self.table.setItem(row, 3, QTableWidgetItem(raddr_str))
        except Exception as e:
            print(f"Error updating table: {e}")
            import traceback
            traceback.print_exc()
