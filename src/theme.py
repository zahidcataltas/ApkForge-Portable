DARK_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #11111B;
    color: #CDD6F4;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

QWidget {
    color: #CDD6F4;
}

QFrame#HeaderBar {
    background-color: #181825;
    border-bottom: 1px solid #313244;
}

QLabel#AppTitle {
    font-size: 18px;
    font-weight: 700;
    color: #FFFFFF;
}

QLabel#AppSubtitle {
    font-size: 12px;
    color: #A6ADC8;
}

QLabel#StatusPillOk {
    background-color: #1E3A2F;
    color: #A6E3A1;
    border: 1px solid #2E6B4E;
    border-radius: 12px;
    padding: 4px 12px;
    font-size: 12px;
    font-weight: 600;
}

QLabel#StatusPillErr {
    background-color: #3E1E28;
    color: #F38BA8;
    border: 1px solid #7A2E44;
    border-radius: 12px;
    padding: 4px 12px;
    font-size: 12px;
    font-weight: 600;
}

QTabWidget::pane {
    border: 1px solid #313244;
    border-radius: 8px;
    background-color: #181825;
    top: -1px;
}

QTabBar::tab {
    background-color: #1E1E2E;
    color: #A6ADC8;
    padding: 9px 18px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    border: 1px solid #313244;
    border-bottom: none;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #181825;
    color: #89B4FA;
    border-bottom: 2px solid #89B4FA;
}

QTabBar::tab:hover:!selected {
    background-color: #252538;
    color: #CDD6F4;
}

QGroupBox {
    background-color: #1E1E2E;
    border: 1px solid #313244;
    border-radius: 8px;
    margin-top: 14px;
    padding: 14px 12px 12px 12px;
    font-weight: 600;
    color: #89B4FA;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}

QLineEdit, QComboBox, QSpinBox {
    background-color: #11111B;
    color: #CDD6F4;
    border: 1px solid #45475A;
    border-radius: 6px;
    padding: 6px 10px;
    min-height: 20px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #89B4FA;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #181825;
    color: #CDD6F4;
    selection-background-color: #313244;
    border: 1px solid #45475A;
}

QPushButton {
    background-color: #313244;
    color: #CDD6F4;
    border: 1px solid #45475A;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #45475A;
}

QPushButton:pressed {
    background-color: #585B70;
}

QPushButton:disabled {
    background-color: #1E1E2E;
    color: #585B70;
    border-color: #313244;
}

QPushButton#PrimaryBtn {
    background-color: #89B4FA;
    color: #11111B;
    border: none;
    padding: 8px 18px;
}

QPushButton#PrimaryBtn:hover {
    background-color: #B4BEFE;
}

QPushButton#PrimaryBtn:disabled {
    background-color: #313244;
    color: #6C7086;
}

QPushButton#SuccessBtn {
    background-color: #A6E3A1;
    color: #11111B;
    border: none;
    padding: 8px 18px;
}

QPushButton#SuccessBtn:hover {
    background-color: #C3F0BE;
}

QPushButton#DangerBtn {
    background-color: #F38BA8;
    color: #11111B;
    border: none;
}

QPushButton#DangerBtn:hover {
    background-color: #F5A9BE;
}

QCheckBox, QRadioButton {
    spacing: 8px;
    color: #CDD6F4;
}

QCheckBox::indicator, QRadioButton::indicator {
    width: 16px;
    height: 16px;
}

QPlainTextEdit, QTextEdit {
    background-color: #11111B;
    color: #CDD6F4;
    border: 1px solid #313244;
    border-radius: 6px;
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
    font-size: 12.5px;
    selection-background-color: #45475A;
}

QTreeWidget, QListWidget {
    background-color: #11111B;
    color: #CDD6F4;
    border: 1px solid #313244;
    border-radius: 6px;
    outline: none;
}

QTreeWidget::item:selected, QListWidget::item:selected {
    background-color: #313244;
    color: #89B4FA;
}

QTreeWidget::item:hover, QListWidget::item:hover {
    background-color: #1E1E2E;
}

QProgressBar {
    background-color: #11111B;
    border: 1px solid #313244;
    border-radius: 5px;
    height: 10px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #89B4FA;
    border-radius: 4px;
}

QSplitter::handle {
    background-color: #313244;
}

QStatusBar {
    background-color: #181825;
    color: #A6ADC8;
    border-top: 1px solid #313244;
}
"""
