from datetime import datetime

from PySide6.QtCore import QPointF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .styles import DASHBOARD_STYLE


COMMON_PORTS = {
    20: "FTP data",
    21: "FTP",
    22: "SSH",
    25: "SMTP",
    53: "DNS",
    80: "HTTP",
    110: "POP3",
    123: "NTP",
    143: "IMAP",
    443: "HTTPS",
    465: "SMTPS",
    587: "SMTP submission",
    993: "IMAPS",
    995: "POP3S",
    3389: "Remote Desktop",
    5353: "mDNS",
    8883: "MQTT over TLS",
}
COMMON_PORT_SET = set(COMMON_PORTS)
INTERVALS_MS = {"1s": 1000, "5s": 5000, "10s": 10000, "30s": 30000}
RANGE_SECONDS = {
    "Last 30s": 30,
    "Last 60s": 60,
    "Last 5 min": 300,
    "Last 15 min": 900,
}


class DataLoader(QThread):
    data_loaded = Signal(list)
    load_failed = Signal(str)

    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor

    def run(self):
        try:
            self.data_loaded.emit(self.monitor.get_active_processes())
        except Exception as e:
            self.load_failed.emit(str(e))


class MetricTile(QFrame):
    clicked = Signal(str)

    def __init__(self, label, filter_value="", value="0.0 KB/s"):
        super().__init__()
        self.filter_value = filter_value
        self.setObjectName("MetricTile")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        self.label = QLabel(label.upper())
        self.label.setObjectName("MetricLabel")

        self.value = QLabel(value)
        self.value.setObjectName("MetricValue")

        self.context = QLabel("Waiting for data")
        self.context.setObjectName("MetricContext")

        layout.addWidget(self.label)
        layout.addWidget(self.value)
        layout.addWidget(self.context)

    def set_value(self, value, context=None, state="normal"):
        self.value.setText(value)
        if context is not None:
            self.context.setText(context)
        self.setProperty("state", state)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event):
        if self.filter_value and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.filter_value)
        super().mousePressEvent(event)


class NetworkGraph(QWidget):
    def __init__(self):
        super().__init__()
        self.samples = []
        self.range_seconds = 60
        self.hover_index = None
        self.setMinimumHeight(220)
        self.setMouseTracking(True)
        self.setObjectName("NetworkGraph")

    def set_range_seconds(self, seconds):
        self.range_seconds = seconds
        self.update()

    def set_samples(self, samples):
        self.samples = samples[-self.range_seconds :]
        self.update()

    def mouseMoveEvent(self, event):
        if len(self.samples) < 2:
            return
        rect = self._chart_rect()
        x = event.position().x()
        if x < rect.left() or x > rect.right():
            self.hover_index = None
            self.update()
            return
        relative = (x - rect.left()) / max(rect.width(), 1)
        self.hover_index = max(0, min(len(self.samples) - 1, round(relative * (len(self.samples) - 1))))
        sample = self.samples[self.hover_index]
        self.setToolTip(
            f"{sample['time']}\n"
            f"Download: {format_speed(sample['down'])}\n"
            f"Upload: {format_speed(sample['up'])}\n"
            f"Connections: {sample['connections']}"
        )
        self.update()

    def leaveEvent(self, event):
        self.hover_index = None
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#151a1d"))

        rect = self._chart_rect()
        axis_color = QColor("#8f9aa0")
        grid_pen = QPen(QColor("#283136"))
        grid_pen.setWidth(1)
        painter.setPen(grid_pen)

        if len(self.samples) < 2:
            painter.setPen(axis_color)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "Scanning network traffic...")
            return

        max_value = max(max(sample["up"], sample["down"]) for sample in self.samples)
        max_value = max(max_value, 1024)

        for i in range(5):
            ratio = i / 4
            y = rect.bottom() - rect.height() * ratio
            painter.drawLine(rect.left(), int(y), rect.right(), int(y))
            painter.setPen(axis_color)
            painter.drawText(8, int(y) + 4, format_speed(max_value * ratio))
            painter.setPen(grid_pen)

        self._draw_area(
            painter,
            rect,
            [sample["down"] for sample in self.samples],
            max_value,
            QColor(29, 140, 248, 150),
            QColor("#1d8cf8"),
        )
        self._draw_area(
            painter,
            rect,
            [sample["up"] for sample in self.samples],
            max_value,
            QColor(76, 175, 80, 125),
            QColor("#4caf50"),
        )

        self._draw_time_labels(painter, rect)
        self._draw_peak_marker(painter, rect, max_value)
        self._draw_hover_marker(painter, rect)

    def _chart_rect(self):
        return self.rect().adjusted(78, 14, -18, -30)

    def _draw_area(self, painter, rect, values, max_value, fill_color, line_color):
        count = len(values)
        if count < 2:
            return

        path = QPainterPath()
        bottom = rect.bottom()
        for index, value in enumerate(values):
            x = rect.left() + rect.width() * index / (count - 1)
            y = bottom - rect.height() * min(value, max_value) / max_value
            point = QPointF(x, y)
            if index == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)

        area = QPainterPath(path)
        area.lineTo(rect.right(), bottom)
        area.lineTo(rect.left(), bottom)
        area.closeSubpath()
        painter.fillPath(area, fill_color)

        pen = QPen(line_color)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawPath(path)

    def _draw_time_labels(self, painter, rect):
        painter.setPen(QColor("#8f9aa0"))
        labels = [
            f"{self.range_seconds}s ago",
            f"{int(self.range_seconds * 0.75)}s",
            f"{int(self.range_seconds * 0.5)}s",
            f"{int(self.range_seconds * 0.25)}s",
            "now",
        ]
        for index, label in enumerate(labels):
            x = rect.left() + rect.width() * index / 4
            painter.drawText(int(x) - 22, rect.bottom() + 22, label)

    def _draw_peak_marker(self, painter, rect, max_value):
        values = [sample["down"] for sample in self.samples]
        peak = max(values)
        peak_index = values.index(peak)
        x = rect.left() + rect.width() * peak_index / max(len(values) - 1, 1)
        y = rect.bottom() - rect.height() * peak / max_value
        painter.setPen(QPen(QColor("#f5c542"), 2))
        painter.drawEllipse(QPointF(x, y), 4, 4)
        painter.drawText(int(x) + 8, int(y) - 8, f"Peak {format_speed(peak)}")

    def _draw_hover_marker(self, painter, rect):
        if self.hover_index is None or not self.samples:
            return
        x = rect.left() + rect.width() * self.hover_index / max(len(self.samples) - 1, 1)
        painter.setPen(QPen(QColor("#dbe2e5"), 1))
        painter.drawLine(int(x), rect.top(), int(x), rect.bottom())


class UsageRow(QFrame):
    filter_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.filter_text = ""
        self.setObjectName("UsageRow")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.name = QLabel()
        self.name.setObjectName("UsageName")
        self.value = QLabel()
        self.value.setObjectName("UsageValue")
        top.addWidget(self.name, 1)
        top.addWidget(self.value)

        self.detail = QLabel()
        self.detail.setObjectName("UsageDetail")

        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(5)

        layout.addLayout(top)
        layout.addWidget(self.detail)
        layout.addWidget(self.bar)

    def set_data(self, item, max_value):
        self.filter_text = item.get("filter", "")
        value = item["value"]
        percent = 0 if item.get("total", 0) <= 0 else value / item["total"] * 100
        self.name.setText(item["name"])
        self.value.setText(format_speed(value))
        self.detail.setText(f"{percent:.0f}% of current total")
        self.bar.setValue(0 if max_value <= 0 else int((value / max_value) * 1000))

    def mousePressEvent(self, event):
        if self.filter_text and event.button() == Qt.MouseButton.LeftButton:
            self.filter_requested.emit(self.filter_text)
        super().mousePressEvent(event)


class UsageColumn(QFrame):
    filter_requested = Signal(str)

    def __init__(self, title):
        super().__init__()
        self.setObjectName("UsageColumn")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        title_label = QLabel(title)
        title_label.setObjectName("UsageTitle")
        layout.addWidget(title_label)

        self.rows = []
        for _ in range(6):
            row = UsageRow()
            row.filter_requested.connect(self.filter_requested)
            self.rows.append(row)
            layout.addWidget(row)

        self.empty_label = QLabel("No active data")
        self.empty_label.setObjectName("MutedText")
        layout.addWidget(self.empty_label)
        layout.addStretch(1)

    def update_items(self, items):
        max_value = max([item["value"] for item in items], default=0)
        self.empty_label.setVisible(not items)
        for index, row in enumerate(self.rows):
            if index < len(items):
                row.setVisible(True)
                row.set_data(items[index], max_value)
            else:
                row.setVisible(False)


class BandwidthUsageMonitor(QFrame):
    filter_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("BandwidthUsageMonitor")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Bandwidth Usage Monitor")
        title.setObjectName("SectionTitle")
        self.note = QLabel("Live estimate from active connections")
        self.note.setObjectName("StatusText")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.note)
        layout.addLayout(header)

        columns = QHBoxLayout()
        columns.setSpacing(10)
        self.apps = UsageColumn("Apps")
        self.hosts = UsageColumn("Hosts")
        self.traffic = UsageColumn("Traffic Type")
        self.networks = UsageColumn("Network")
        for column in (self.apps, self.hosts, self.traffic, self.networks):
            column.filter_requested.connect(self.filter_requested)
            columns.addWidget(column)
        layout.addLayout(columns)

    def update_usage(self, connections, up_speed, down_speed):
        total_speed = max(up_speed + down_speed, 0)
        if not connections:
            for column in (self.apps, self.hosts, self.traffic, self.networks):
                column.update_items([])
            return

        app_usage = {}
        host_usage = {}
        traffic_usage = {}
        network_usage = {
            "Download": {
                "name": "Download",
                "value": down_speed,
                "filter": "",
                "total": total_speed,
            },
            "Upload": {
                "name": "Upload",
                "value": up_speed,
                "filter": "",
                "total": total_speed,
            },
        }

        for conn in connections:
            self._add_usage(app_usage, conn["process"], conn["estimated_speed"], f"process:{conn['process']}")
            self._add_usage(host_usage, conn["remote_ip"], conn["estimated_speed"], f"remote:{conn['remote_ip']}")
            traffic_name = traffic_label(conn["remote_port"])
            self._add_usage(traffic_usage, traffic_name, conn["estimated_speed"], f"port:{conn['remote_port']}")

        self.apps.update_items(self._top_items(app_usage, total_speed))
        self.hosts.update_items(self._top_items(host_usage, total_speed))
        self.traffic.update_items(self._top_items(traffic_usage, total_speed))
        self.networks.update_items(sorted(network_usage.values(), key=lambda item: item["value"], reverse=True))

    def _add_usage(self, bucket, name, value, filter_text):
        if name not in bucket:
            bucket[name] = {"name": name, "value": 0, "filter": filter_text}
        bucket[name]["value"] += value

    def _top_items(self, values, total_speed):
        items = sorted(values.values(), key=lambda item: item["value"], reverse=True)[:6]
        for item in items:
            item["total"] = total_speed
        return items


class FilterChip(QPushButton):
    remove_requested = Signal(str)

    def __init__(self, token):
        super().__init__(f"{token} x")
        self.token = token
        self.setObjectName("FilterChip")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(lambda: self.remove_requested.emit(self.token))


class DetailsDrawer(QFrame):
    filter_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.connection = None
        self.setObjectName("DetailsDrawer")
        self.setMinimumWidth(300)
        self.setMaximumWidth(360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Connection Details")
        title.setObjectName("SectionTitle")
        self.close_button = QPushButton("Close")
        self.close_button.setObjectName("SecondaryButton")
        self.close_button.clicked.connect(self.hide)
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.close_button)
        layout.addLayout(header)

        self.summary = QLabel("Select a connection to inspect it.")
        self.summary.setObjectName("MutedText")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)

        self.fields = {}
        for label in (
            "Process",
            "PID",
            "Protocol",
            "Remote",
            "Local",
            "Status",
            "Estimated Speed",
            "First Seen",
            "Last Active",
            "Risk",
        ):
            row = QVBoxLayout()
            key = QLabel(label)
            key.setObjectName("DrawerLabel")
            value = QLabel("-")
            value.setObjectName("DrawerValue")
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            row.addWidget(key)
            row.addWidget(value)
            layout.addLayout(row)
            self.fields[label] = value

        self.copy_button = QPushButton("Copy details")
        self.process_button = QPushButton("Filter by process")
        self.host_button = QPushButton("Filter by host")
        self.copy_button.clicked.connect(self.copy_details)
        self.process_button.clicked.connect(self.filter_process)
        self.host_button.clicked.connect(self.filter_host)
        layout.addWidget(self.copy_button)
        layout.addWidget(self.process_button)
        layout.addWidget(self.host_button)
        layout.addStretch(1)
        self.hide()

    def set_connection(self, connection):
        self.connection = connection
        self.summary.setText("Estimated bandwidth and risk are heuristic, not security verdicts.")
        values = {
            "Process": connection["process"],
            "PID": str(connection["pid"]),
            "Protocol": connection["protocol"],
            "Remote": connection["remote"],
            "Local": connection["local"],
            "Status": connection["status"],
            "Estimated Speed": format_speed(connection["estimated_speed"]),
            "First Seen": connection["first_seen"],
            "Last Active": connection["last_seen"],
            "Risk": connection["risk"],
        }
        for key, value in values.items():
            self.fields[key].setText(value)
        self.show()

    def copy_details(self):
        if not self.connection:
            return
        text = "\n".join(
            f"{key}: {value.text()}"
            for key, value in self.fields.items()
        )
        QApplication.clipboard().setText(text)

    def filter_process(self):
        if self.connection:
            self.filter_requested.emit(f"process:{self.connection['process']}")

    def filter_host(self):
        if self.connection:
            self.filter_requested.emit(f"remote:{self.connection['remote_ip']}")


class Dashboard(QMainWindow):
    def __init__(self, monitor):
        super().__init__()
        self.monitor = monitor
        self.raw_processes = []
        self.connections = []
        self.filtered_connections = []
        self.connection_seen = {}
        self.history = []
        self.last_up_speed = 0.0
        self.previous_up_speed = 0.0
        self.last_down_speed = 0.0
        self.previous_down_speed = 0.0
        self.quick_filter = "All"

        self.setWindowTitle("Internet Speed Meter")
        self.resize(1220, 860)
        self.setMinimumSize(920, 640)
        self.setStyleSheet(DASHBOARD_STYLE)

        self.init_ui()

        self.loader = DataLoader(self.monitor)
        self.loader.data_loaded.connect(self.update_table)
        self.loader.load_failed.connect(self.handle_load_failed)
        self.loader.finished.connect(self.finish_refresh)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start(INTERVALS_MS[self.interval_combo.currentText()])

    def init_ui(self):
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.setCentralWidget(root)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("DashboardScroll")
        content = QWidget()
        scroll.setWidget(content)
        root_layout.addWidget(scroll, 1)

        layout = QVBoxLayout(content)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)

        layout.addLayout(self._build_header())
        layout.addWidget(self._build_graph_panel())
        layout.addLayout(self._build_metrics())

        self.insights = QLabel("Network Insights will appear after the first scan.")
        self.insights.setObjectName("Insights")
        self.insights.setWordWrap(True)
        layout.addWidget(self.insights)

        self.usage_monitor = BandwidthUsageMonitor()
        self.usage_monitor.filter_requested.connect(self.add_filter_token)
        layout.addWidget(self.usage_monitor)

        layout.addWidget(self._build_connections_panel(), 1)

        self.drawer = DetailsDrawer()
        self.drawer.filter_requested.connect(self.add_filter_token)
        root_layout.addWidget(self.drawer)

    def _build_header(self):
        header = QHBoxLayout()
        header.setSpacing(12)

        title_group = QVBoxLayout()
        title_group.setSpacing(2)
        self.lbl_title = QLabel("Network Dashboard")
        self.lbl_title.setObjectName("PageTitle")
        self.lbl_subtitle = QLabel("Live throughput and active TCP connections")
        self.lbl_subtitle.setObjectName("PageSubtitle")
        title_group.addWidget(self.lbl_title)
        title_group.addWidget(self.lbl_subtitle)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.auto_refresh = QCheckBox("Auto-refresh")
        self.auto_refresh.setChecked(True)
        self.auto_refresh.toggled.connect(self.toggle_auto_refresh)

        self.interval_combo = QComboBox()
        self.interval_combo.addItems(["1s", "5s", "10s", "30s"])
        self.interval_combo.setCurrentText("5s")
        self.interval_combo.currentTextChanged.connect(self.update_refresh_interval)

        self.last_updated = QLabel("Last updated: Waiting")
        self.last_updated.setObjectName("StatusText")

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setAccessibleName("Refresh network scan")
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_button.clicked.connect(self.refresh_data)

        controls.addWidget(self.auto_refresh)
        controls.addWidget(self.interval_combo)
        controls.addWidget(self.last_updated)
        controls.addWidget(self.refresh_button)

        header.addLayout(title_group, 1)
        header.addLayout(controls)
        return header

    def _build_graph_panel(self):
        graph_panel = QFrame()
        graph_panel.setObjectName("VisualNetworkPanel")
        graph_layout = QVBoxLayout(graph_panel)
        graph_layout.setContentsMargins(14, 12, 14, 12)
        graph_layout.setSpacing(10)

        graph_header = QHBoxLayout()
        graph_title = QLabel("Visual Network Monitoring")
        graph_title.setObjectName("SectionTitle")
        self.graph_legend = QLabel(
            '<span style="color:#1d8cf8;">●</span> Download   '
            '<span style="color:#4caf50;">●</span> Upload'
        )
        self.graph_legend.setObjectName("StatusText")
        self.graph_legend.setTextFormat(Qt.TextFormat.RichText)

        self.range_combo = QComboBox()
        self.range_combo.addItems(["Last 30s", "Last 60s", "Last 5 min", "Last 15 min"])
        self.range_combo.setCurrentText("Last 60s")
        self.range_combo.currentTextChanged.connect(self.update_graph_range)

        graph_header.addWidget(graph_title)
        graph_header.addStretch(1)
        graph_header.addWidget(self.graph_legend)
        graph_header.addWidget(self.range_combo)

        self.network_graph = NetworkGraph()
        graph_layout.addLayout(graph_header)
        graph_layout.addWidget(self.network_graph)
        return graph_panel

    def _build_metrics(self):
        metrics = QGridLayout()
        metrics.setHorizontalSpacing(10)
        metrics.setVerticalSpacing(10)
        self.download_tile = MetricTile("Download")
        self.upload_tile = MetricTile("Upload")
        self.connection_tile = MetricTile("Connections", "status:ESTABLISHED", "0")
        self.peak_tile = MetricTile("Peak Download", "", "0.0 KB/s")
        for tile in (self.download_tile, self.upload_tile, self.connection_tile, self.peak_tile):
            tile.clicked.connect(self.add_filter_token)

        metrics.addWidget(self.download_tile, 0, 0)
        metrics.addWidget(self.upload_tile, 0, 1)
        metrics.addWidget(self.connection_tile, 0, 2)
        metrics.addWidget(self.peak_tile, 0, 3)
        return metrics

    def _build_connections_panel(self):
        panel = QFrame()
        panel.setObjectName("ConnectionsPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Connections")
        title.setObjectName("SectionTitle")
        self.lbl_status = QLabel("Waiting for data")
        self.lbl_status.setObjectName("StatusText")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.lbl_status)
        layout.addLayout(header)

        self.state_label = QLabel("Scanning network connections...")
        self.state_label.setObjectName("StateText")
        self.state_label.setWordWrap(True)
        layout.addWidget(self.state_label)

        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search or use filters like process:msedge.exe, port:443, status:ESTABLISHED")
        self.search.textChanged.connect(self.apply_filter)
        filter_bar.addWidget(self.search, 1)
        layout.addLayout(filter_bar)

        self.chip_layout = QHBoxLayout()
        self.chip_layout.setSpacing(6)
        self.chip_layout.addStretch(1)
        layout.addLayout(self.chip_layout)

        quick_filters = QHBoxLayout()
        quick_filters.setSpacing(8)
        self.quick_buttons = {}
        for name in ("All", "Established", "Unknown hosts", "New connections", "Unusual ports"):
            button = QPushButton(name)
            button.setObjectName("QuickFilter")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, n=name: self.set_quick_filter(n))
            self.quick_buttons[name] = button
            quick_filters.addWidget(button)
        quick_filters.addStretch(1)
        layout.addLayout(quick_filters)
        self.quick_buttons["All"].setChecked(True)

        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels(
            [
                "Process",
                "PID",
                "Protocol",
                "Remote Address",
                "Local Address",
                "Speed",
                "Status",
                "First Seen",
                "Risk",
            ]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(True)
        self.table.itemSelectionChanged.connect(self.open_selected_connection)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        for column in (5, 6, 7, 8):
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table, 1)
        return panel

    def refresh_data(self):
        if not self.isVisible():
            return
        if self.loader.isRunning():
            return
        self.refresh_button.setEnabled(False)
        self.refresh_button.setText("Scanning...")
        self.lbl_status.setText("Scanning...")
        self.state_label.setText("Scanning network connections...")
        self.loader.start()

    def finish_refresh(self):
        self.refresh_button.setEnabled(True)
        self.refresh_button.setText("Refresh")

    def handle_load_failed(self, message):
        self.state_label.setText("Could not refresh network data. Try again.")
        self.lbl_status.setText("Refresh failed")

    def toggle_auto_refresh(self, enabled):
        if enabled:
            self.timer.start(INTERVALS_MS[self.interval_combo.currentText()])
        else:
            self.timer.stop()
        self.update_metric_contexts()

    def update_refresh_interval(self, text):
        if self.auto_refresh.isChecked():
            self.timer.start(INTERVALS_MS[text])
        self.update_metric_contexts()

    def update_graph_range(self, text):
        self.network_graph.set_range_seconds(RANGE_SECONDS[text])
        self.network_graph.set_samples(self.history)

    def stop(self):
        if self.loader.isRunning():
            self.loader.wait(3000)

    def update_stats(self, up_speed, down_speed, top_process, usage):
        self.previous_up_speed = self.last_up_speed
        self.previous_down_speed = self.last_down_speed
        self.last_up_speed = up_speed
        self.last_down_speed = down_speed

        self.history.append(
            {
                "time": datetime.now().strftime("%H:%M:%S"),
                "up": up_speed,
                "down": down_speed,
                "connections": len(self.connections),
            }
        )
        self.history = self.history[-900:]

        self.update_metric_contexts()
        self.network_graph.set_samples(self.history)
        self.refresh_enriched_connections()
        self.usage_monitor.update_usage(self.connections, up_speed, down_speed)
        self.update_insights()
        self.apply_filter()

    def update_table(self, processes):
        self.raw_processes = processes
        self.refresh_enriched_connections()
        now = datetime.now().strftime("%H:%M:%S")
        self.last_updated.setText(f"Last updated: {now}")
        self.connection_tile.set_value(
            str(len(self.connections)),
            self.connection_context(),
            self.connection_state(),
        )
        self.update_metric_contexts()
        self.usage_monitor.update_usage(
            self.connections,
            self.last_up_speed,
            self.last_down_speed,
        )
        self.update_insights()
        self.apply_filter()

    def refresh_enriched_connections(self):
        now = datetime.now().strftime("%H:%M:%S")
        total_speed = self.last_up_speed + self.last_down_speed
        estimated_speed = total_speed / max(len(self.raw_processes), 1) if self.raw_processes else 0
        process_counts = {}
        for proc in self.raw_processes:
            name = proc.get("name", "Unknown")
            process_counts[name] = process_counts.get(name, 0) + 1

        connections = []
        for proc in self.raw_processes:
            connection = self.enrich_connection(proc, now, estimated_speed, process_counts)
            connections.append(connection)
        self.connections = connections

    def enrich_connection(self, proc, now, estimated_speed, process_counts):
        remote_ip, remote_port = split_address(proc.get("raddr"))
        local_ip, local_port = split_address(proc.get("laddr"))
        process = proc.get("name") or "Unknown"
        pid = proc.get("pid", "?")
        status = proc.get("status", "UNKNOWN")
        key = f"{pid}|{process}|{local_ip}:{local_port}|{remote_ip}:{remote_port}|{status}"
        first_seen = self.connection_seen.setdefault(key, now)
        risk = self.risk_for_connection(process, remote_ip, remote_port, process_counts.get(process, 0))
        return {
            "key": key,
            "pid": pid,
            "process": process,
            "protocol": "TCP",
            "remote_ip": remote_ip,
            "remote_port": remote_port,
            "remote": format_endpoint(remote_ip, remote_port),
            "local_ip": local_ip,
            "local_port": local_port,
            "local": format_endpoint(local_ip, local_port),
            "status": status,
            "first_seen": first_seen,
            "last_seen": now,
            "estimated_speed": estimated_speed,
            "risk": risk,
            "is_new": first_seen == now,
            "traffic_type": traffic_label(remote_port),
        }

    def risk_for_connection(self, process, remote_ip, remote_port, process_count):
        if process.lower() in ("unknown", "system idle process"):
            return "Unknown"
        if remote_ip in ("N/A", "?", "Unknown host"):
            return "Unknown"
        if remote_port and remote_port not in COMMON_PORT_SET:
            return "Needs review"
        if process_count >= 20:
            return "Needs review"
        if self.last_up_speed > max(self.last_down_speed * 1.5, 1024 * 1024):
            return "Needs review"
        return "Normal"

    def update_metric_contexts(self):
        peak_down = max([sample["down"] for sample in self.history], default=0)
        self.download_tile.set_value(
            format_speed(self.last_down_speed),
            trend_context(self.last_down_speed, self.previous_down_speed),
            activity_state(self.last_down_speed),
        )
        self.upload_tile.set_value(
            format_speed(self.last_up_speed),
            upload_context(self.last_up_speed, self.last_down_speed, self.previous_up_speed),
            "warning" if self.last_up_speed > max(self.last_down_speed * 1.5, 1024 * 1024) else activity_state(self.last_up_speed),
        )
        self.connection_tile.set_value(
            str(len(self.connections)),
            self.connection_context(),
            self.connection_state(),
        )
        self.peak_tile.set_value(
            format_speed(peak_down),
            f"Within {self.range_combo.currentText().lower()}",
            "normal",
        )

    def connection_context(self):
        new_count = sum(1 for conn in self.connections if conn["is_new"])
        if not self.connections:
            return "No active TCP connections"
        if new_count:
            return f"{new_count} new in last scan"
        return "Auto-refresh active" if self.auto_refresh.isChecked() else "Auto-refresh paused"

    def connection_state(self):
        if any(conn["risk"] == "Needs review" for conn in self.connections):
            return "warning"
        if any(conn["risk"] == "Unknown" for conn in self.connections):
            return "unknown"
        return "normal"

    def update_insights(self):
        if not self.connections:
            self.insights.setText("Network Insights: No active TCP connections found. Your network appears idle.")
            self.state_label.setText("No active TCP connections found. Your network appears idle.")
            return

        app_totals = {}
        unusual_ports = set()
        unknown_count = 0
        for conn in self.connections:
            app_totals[conn["process"]] = app_totals.get(conn["process"], 0) + conn["estimated_speed"]
            if conn["remote_port"] and conn["remote_port"] not in COMMON_PORT_SET:
                unusual_ports.add(conn["remote_port"])
            if conn["risk"] == "Unknown":
                unknown_count += 1

        top_app, top_value = max(app_totals.items(), key=lambda item: item[1])
        total = max(self.last_up_speed + self.last_down_speed, 1)
        share = top_value / total * 100
        traffic_note = "Upload activity is low."
        if self.last_up_speed > max(self.last_down_speed * 1.5, 1024 * 1024):
            traffic_note = "Unusual upload activity needs review."
        elif self.last_down_speed > 2 * 1024 * 1024:
            traffic_note = "High download activity detected."

        review_notes = []
        if unusual_ports:
            ports = ", ".join(str(port) for port in sorted(unusual_ports)[:4])
            review_notes.append(f"Unusual ports observed: {ports}.")
        if unknown_count:
            review_notes.append(f"{unknown_count} unknown connection(s) need review.")
        if not review_notes:
            review_notes.append("No unusual ports detected.")

        self.insights.setText(
            "Network Insights: "
            f"{top_app} accounts for about {share:.0f}% of estimated active traffic. "
            f"{traffic_note} {len(self.connections)} active TCP connection(s). "
            + " ".join(review_notes)
        )
        self.state_label.setText("")

    def add_filter_token(self, token):
        if not token:
            return
        current = self.search.text().strip()
        tokens = current.split()
        if token not in tokens:
            tokens.append(token)
        self.search.setText(" ".join(tokens).strip())

    def remove_filter_token(self, token):
        tokens = [item for item in self.search.text().split() if item != token]
        self.search.setText(" ".join(tokens))

    def refresh_chips(self, structured_tokens):
        while self.chip_layout.count() > 1:
            item = self.chip_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        for token in structured_tokens:
            chip = FilterChip(token)
            chip.remove_requested.connect(self.remove_filter_token)
            self.chip_layout.insertWidget(self.chip_layout.count() - 1, chip)

    def set_quick_filter(self, name):
        self.quick_filter = name
        for key, button in self.quick_buttons.items():
            button.setChecked(key == name)
        self.apply_filter()

    def apply_filter(self):
        plain_terms, structured = parse_query(self.search.text())
        structured_tokens = [f"{key}:{value}" for key, value in structured]
        self.refresh_chips(structured_tokens)

        filtered = []
        for conn in self.connections:
            if not self.matches_quick_filter(conn):
                continue
            if not self.matches_structured(conn, structured):
                continue
            haystack = " ".join(str(conn[key]) for key in (
                "process",
                "pid",
                "protocol",
                "remote",
                "local",
                "status",
                "risk",
                "traffic_type",
            )).lower()
            if all(term in haystack for term in plain_terms):
                filtered.append(conn)

        self.filtered_connections = filtered
        self.populate_table(filtered)

    def matches_quick_filter(self, conn):
        if self.quick_filter == "All":
            return True
        if self.quick_filter == "Established":
            return conn["status"].upper() == "ESTABLISHED"
        if self.quick_filter == "Unknown hosts":
            return conn["risk"] == "Unknown"
        if self.quick_filter == "New connections":
            return conn["is_new"]
        if self.quick_filter == "Unusual ports":
            return bool(conn["remote_port"] and conn["remote_port"] not in COMMON_PORT_SET)
        return True

    def matches_structured(self, conn, structured):
        for key, value in structured:
            target = value.lower()
            if key == "process" and target not in conn["process"].lower():
                return False
            if key == "status" and target not in conn["status"].lower():
                return False
            if key == "port" and target not in str(conn["remote_port"]):
                return False
            if key == "pid" and target not in str(conn["pid"]):
                return False
            if key == "remote" and target not in conn["remote"].lower():
                return False
            if key == "direction":
                continue
        return True

    def populate_table(self, connections):
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(connections))

        for row, conn in enumerate(connections):
            values = [
                conn["process"],
                str(conn["pid"]),
                conn["protocol"],
                conn["remote"],
                conn["local"],
                format_speed(conn["estimated_speed"]),
                conn["status"],
                conn["first_seen"],
                conn["risk"],
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setData(Qt.ItemDataRole.UserRole, conn["key"])
                if col == 8:
                    item.setForeground(risk_color(conn["risk"]))
                self.table.setItem(row, col, item)

        self.table.setSortingEnabled(True)
        self.lbl_status.setText(f"{len(connections)} of {len(self.connections)} connection(s)")
        if not self.connections:
            self.state_label.setText("No active TCP connections found. Your network appears idle.")
        elif not connections:
            self.state_label.setText("No connections match the current filters.")
        else:
            self.state_label.setText("")

    def open_selected_connection(self):
        items = self.table.selectedItems()
        if not items:
            return
        key = items[0].data(Qt.ItemDataRole.UserRole)
        connection = next((conn for conn in self.connections if conn["key"] == key), None)
        if connection:
            self.drawer.set_connection(connection)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_data()


def parse_query(text):
    plain_terms = []
    structured = []
    for token in text.strip().split():
        if ":" in token:
            key, value = token.split(":", 1)
            key = key.lower()
            if key in {"process", "status", "port", "pid", "remote", "direction"} and value:
                structured.append((key, value))
                continue
        plain_terms.append(token.lower())
    return plain_terms, structured


def split_address(address):
    if not address:
        return "N/A", 0
    ip = getattr(address, "ip", address[0] if len(address) > 0 else "N/A")
    port = getattr(address, "port", address[1] if len(address) > 1 else 0)
    return str(ip), int(port or 0)


def format_endpoint(ip, port):
    if not ip or ip == "N/A":
        return "N/A"
    return f"{ip}:{port}" if port else ip


def traffic_label(port):
    if not port:
        return "Unknown"
    label = COMMON_PORTS.get(port)
    if label:
            return f"{label} - TCP {port}"
    return f"TCP {port}"


def format_speed(bytes_sec):
    if bytes_sec < 1024:
        return f"{bytes_sec:.1f} B/s"
    if bytes_sec < 1024 * 1024:
        return f"{bytes_sec / 1024:.1f} KB/s"
    return f"{bytes_sec / (1024 * 1024):.1f} MB/s"


def trend_context(current, previous):
    if previous <= 0 and current <= 0:
        return "Low activity"
    if previous <= 0:
        return "New activity"
    change = (current - previous) / previous * 100
    direction = "up" if change >= 0 else "down"
    return f"{abs(change):.0f}% {direction} from previous scan"


def upload_context(upload, download, previous):
    if upload < 64 * 1024:
        return "Low activity"
    if upload > max(download * 1.5, 1024 * 1024):
        return "Needs review"
    return trend_context(upload, previous)


def activity_state(value):
    if value > 5 * 1024 * 1024:
        return "warning"
    if value < 64 * 1024:
        return "low"
    return "normal"


def risk_color(risk):
    if risk == "Needs review":
        return QColor("#f5c542")
    if risk == "Unknown":
        return QColor("#ef7777")
    return QColor("#8fd19e")
