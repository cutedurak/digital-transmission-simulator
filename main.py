import sys
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication
from src.gui import MainWindow


APP_STYLESHEET = """
QWidget {
    background-color: #171b22;
    color: #e8edf5;
    font-family: "Segoe UI", "Arial", sans-serif;
    font-size: 10pt;
}
QMainWindow { background-color: #171b22; }
QLabel#pageTitle {
    color: #f3f6fb;
    font-size: 20px;
    font-weight: 650;
    padding-bottom: 5px;
}
QGroupBox {
    background-color: #202630;
    border: 1px solid #354153;
    border-radius: 10px;
    margin-top: 13px;
    padding-top: 9px;
    font-weight: 600;
    color: #dce7f7;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 15px;
    padding: 0 7px;
    color: #8ebcff;
}
QLabel { background: transparent; }
QLabel#statusLabel {
    color: #b7c5d8;
    background-color: #202630;
    border: 1px solid #303b4b;
    border-radius: 7px;
    padding: 9px 12px;
}
QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #111720;
    color: #f0f4fa;
    border: 1px solid #3b485b;
    border-radius: 6px;
    padding: 7px 10px;
    min-height: 22px;
    selection-background-color: #2868b2;
}
QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover { border-color: #6b9edb; }
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border: 1px solid #62a5f8; }
QComboBox QAbstractItemView {
    background-color: #202630;
    color: #edf3fb;
    border: 1px solid #46556b;
    selection-background-color: #285d98;
    padding: 4px;
}
QPushButton {
    background-color: #2a3442;
    color: #edf3fb;
    border: 1px solid #43536a;
    border-radius: 7px;
    padding: 8px 13px;
    font-weight: 600;
}
QPushButton:hover { background-color: #35465c; border-color: #6d91bd; }
QPushButton:pressed { background-color: #202b39; }
QPushButton:disabled { color: #778395; background-color: #242a33; border-color: #303844; }
QPushButton#primaryButton {
    background-color: #2367b5;
    border: 1px solid #3985d9;
    color: white;
}
QPushButton#primaryButton:hover { background-color: #2d79ca; }
QPushButton#accentButton {
    background-color: #244c70;
    border: 1px solid #3976a8;
    color: #f4f8ff;
}
QPushButton#accentButton:hover { background-color: #2c5e89; }
QTabWidget::pane {
    border: 1px solid #354153;
    border-radius: 8px;
    background-color: #202630;
    top: -1px;
}
QTabBar::tab {
    background-color: #202630;
    color: #aebbd0;
    border: 1px solid #354153;
    border-bottom: none;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    padding: 9px 17px;
    margin-right: 4px;
}
QTabBar::tab:selected {
    color: #ffffff;
    background-color: #2b3c52;
    border-color: #4a6b91;
}
QTableWidget {
    background-color: #1b222c;
    alternate-background-color: #222b37;
    color: #e5ecf5;
    border: none;
    border-radius: 6px;
    selection-background-color: #294f78;
    selection-color: white;
}
QHeaderView::section {
    background-color: #2b3747;
    color: #dce8f8;
    border: none;
    border-right: 1px solid #3b485a;
    border-bottom: 1px solid #43536a;
    padding: 9px 6px;
    font-weight: 650;
}
QProgressBar {
    background-color: #111720;
    color: #eaf2fc;
    border: 1px solid #3b485b;
    border-radius: 6px;
    text-align: center;
    min-height: 17px;
}
QProgressBar::chunk { background-color: #347fca; border-radius: 5px; }
QScrollBar:vertical { background: #171b22; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: #46566b; border-radius: 5px; min-height: 25px; }
QScrollBar::handle:vertical:hover { background: #607995; }
QScrollBar:horizontal { background: #171b22; height: 12px; margin: 2px; }
QScrollBar::handle:horizontal { background: #46566b; border-radius: 5px; min-width: 25px; }
QToolTip { background-color: #263345; color: #f4f7fb; border: 1px solid #58708e; padding: 5px 7px; }
"""


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Моделирование цифровых систем передачи информации")
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(APP_STYLESHEET)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
