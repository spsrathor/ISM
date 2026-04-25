OVERLAY_STYLE = """
    QWidget {
        background-color: transparent;
        color: #FFFFFF;
    }
    QLabel {
        font-family: "Segoe UI", sans-serif;
        font-size: 11px;
        font-weight: bold;
        background-color: transparent;
        border: none;
        padding: 0px;
        margin: 0px;
    }
"""

DASHBOARD_STYLE = """
    QMainWindow {
        background-color: #111315;
    }
    QLabel {
        color: #eef2f4;
        font-family: "Segoe UI", sans-serif;
    }
    QLabel#PageTitle {
        color: #f6f8f9;
        font-size: 22px;
        font-weight: 700;
    }
    QLabel#PageSubtitle {
        color: #9ca8ae;
        font-size: 12px;
    }
    QLabel#MetricLabel {
        color: #9ca8ae;
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
    }
    QLabel#MetricValue {
        color: #f7fafb;
        font-size: 22px;
        font-weight: 700;
    }
    QLabel#MetricContext {
        color: #8f9aa0;
        font-size: 12px;
    }
    QLabel#StatusText {
        color: #8f9aa0;
        font-size: 12px;
    }
    QLabel#SectionTitle {
        color: #f6f8f9;
        font-size: 16px;
        font-weight: 700;
    }
    QLabel#UsageTitle {
        color: #f2f5f6;
        font-size: 13px;
        font-weight: 700;
    }
    QLabel#UsageName {
        color: #dbe2e5;
        font-size: 12px;
    }
    QLabel#UsageValue {
        color: #9ca8ae;
        font-size: 12px;
        font-weight: 600;
    }
    QLabel#UsageDetail,
    QLabel#MutedText,
    QLabel#DrawerLabel {
        color: #7f8a90;
        font-size: 11px;
    }
    QLabel#DrawerValue {
        color: #edf3f5;
        font-size: 13px;
        font-weight: 600;
    }
    QLabel#Insights {
        background-color: #171c20;
        color: #dbe2e5;
        border: 1px solid #2c3439;
        border-radius: 6px;
        padding: 10px 12px;
        font-size: 13px;
    }
    QLabel#StateText {
        color: #9ca8ae;
        font-size: 13px;
        padding: 2px 0px;
    }
    QFrame#MetricTile {
        background-color: #1b2023;
        border: 1px solid #2c3439;
        border-radius: 6px;
    }
    QFrame#MetricTile[state="low"] {
        border-color: #344149;
    }
    QFrame#MetricTile[state="normal"] {
        border-color: #284d68;
    }
    QFrame#MetricTile[state="warning"],
    QFrame#MetricTile[state="unknown"] {
        border-color: #8a6a22;
    }
    QFrame#VisualNetworkPanel,
    QFrame#BandwidthUsageMonitor,
    QFrame#ConnectionsPanel,
    QFrame#DetailsDrawer {
        background-color: #151a1d;
        border: 1px solid #2c3439;
        border-radius: 6px;
    }
    QWidget#NetworkGraph {
        background-color: #151a1d;
    }
    QFrame#UsageColumn {
        background-color: #171c20;
        border: 1px solid #283136;
        border-radius: 6px;
    }
    QFrame#UsageRow:hover {
        background-color: #20282d;
    }
    QLineEdit {
        background-color: #171b1e;
        color: #f3f6f7;
        border: 1px solid #313a40;
        border-radius: 6px;
        padding: 8px 10px;
        selection-background-color: #1d8cf8;
    }
    QLineEdit:focus {
        border-color: #1d8cf8;
    }
    QPushButton {
        background-color: #1d8cf8;
        color: #ffffff;
        border: none;
        border-radius: 6px;
        padding: 8px 14px;
        font-weight: 600;
    }
    QPushButton:hover {
        background-color: #3b9fff;
    }
    QPushButton:pressed {
        background-color: #0f75d4;
    }
    QPushButton:disabled {
        background-color: #263036;
        color: #7f8a90;
    }
    QPushButton#SecondaryButton,
    QPushButton#QuickFilter,
    QPushButton#FilterChip {
        background-color: #20272c;
        color: #dbe2e5;
        border: 1px solid #334048;
        border-radius: 6px;
        padding: 6px 10px;
    }
    QPushButton#QuickFilter:checked {
        background-color: #1d8cf8;
        color: #ffffff;
        border-color: #1d8cf8;
    }
    QPushButton#FilterChip {
        background-color: #123f64;
        border-color: #1d8cf8;
    }
    QComboBox {
        background-color: #171b1e;
        color: #eef2f4;
        border: 1px solid #313a40;
        border-radius: 6px;
        padding: 6px 10px;
    }
    QComboBox::drop-down {
        border: none;
        width: 20px;
    }
    QCheckBox {
        color: #dbe2e5;
        spacing: 6px;
    }
    QCheckBox::indicator {
        width: 16px;
        height: 16px;
    }
    QCheckBox::indicator:unchecked {
        border: 1px solid #54616a;
        background-color: #171b1e;
        border-radius: 3px;
    }
    QCheckBox::indicator:checked {
        border: 1px solid #1d8cf8;
        background-color: #1d8cf8;
        border-radius: 3px;
    }
    QScrollArea#DashboardScroll {
        background-color: #111315;
        border: none;
    }
    QProgressBar {
        background-color: #263036;
        border: none;
        border-radius: 2px;
    }
    QProgressBar::chunk {
        background-color: #1d8cf8;
        border-radius: 2px;
    }
    QTableWidget {
        background-color: #171b1e;
        alternate-background-color: #1d2226;
        color: #eef2f4;
        gridline-color: #2b3338;
        border: 1px solid #2c3439;
        border-radius: 6px;
        selection-background-color: #123f64;
        selection-color: #ffffff;
    }
    QHeaderView::section {
        background-color: #22282d;
        color: #b7c0c5;
        padding: 7px;
        border: none;
        border-bottom: 1px solid #323b41;
        font-weight: 600;
    }
    QTableWidget::item {
        padding: 5px;
    }
"""
