import psutil
import time
from PySide6.QtCore import QObject, Signal, QThread

class NetworkStats(QObject):
    # Signal emits (upload_speed, download_speed, top_process_name, top_process_usage)
    stats_updated = Signal(float, float, str, float)

    def __init__(self):
        super().__init__()
        self.running = False
        self._last_net_io = psutil.net_io_counters()
        self._last_time = time.time()
        self._process_cache = {}

    def start_monitoring(self):
        if self.running:
            return
        self.running = True
        self.monitor_thread = QThread()
        self.moveToThread(self.monitor_thread)
        self.monitor_thread.started.connect(self._run)
        self.monitor_thread.start()

    def stop_monitoring(self):
        self.running = False
        if hasattr(self, 'monitor_thread'):
            self.monitor_thread.quit()
            self.monitor_thread.wait()

    def _run(self):
        while self.running:
            current_time = time.time()
            current_net_io = psutil.net_io_counters()
            
            time_delta = current_time - self._last_time
            if time_delta == 0:
                time.sleep(0.1)
                continue

            # Calculate global speed (bytes per second)
            bytes_sent = current_net_io.bytes_sent - self._last_net_io.bytes_sent
            bytes_recv = current_net_io.bytes_recv - self._last_net_io.bytes_recv
            
            upload_speed = bytes_sent / time_delta
            download_speed = bytes_recv / time_delta

            top_process = "All adapters"
            self.stats_updated.emit(upload_speed, download_speed, top_process, 0.0)

            self._last_net_io = current_net_io
            self._last_time = current_time
            
            time.sleep(1)

    def get_active_processes(self):
        """
        Returns a list of processes with active network connections.
        This is heavier and should be called by the dashboard, not the overlay loop.
        """
        processes = []
        try:
            # On Windows, this might require admin privileges for some processes
            connections = psutil.net_connections(kind='inet')
            for conn in connections:
                if conn.status == 'ESTABLISHED' and conn.pid:
                    try:
                        p = psutil.Process(conn.pid)
                        processes.append({
                            'pid': conn.pid,
                            'name': p.name(),
                            'status': conn.status,
                            'laddr': conn.laddr,
                            'raddr': conn.raddr
                        })
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                        continue
        except Exception as e:
            print(f"Error getting processes: {e}")
            import traceback
            traceback.print_exc()
        return processes
