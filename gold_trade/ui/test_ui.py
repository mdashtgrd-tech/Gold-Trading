import sys

from PySide6.QtWidgets import QApplication

from gold_trade.ui.test_ui import *


def main():
    app = QApplication(sys.argv)

    window = QWidget()
    window.setWindowTitle("Gold Trading")
    window.resize(1200, 750)

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()