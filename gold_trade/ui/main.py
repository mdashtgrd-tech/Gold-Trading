
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from gold_trade.ui.splash_screen import SplashScreen
from gold_trade.ui.dashboard import Dashboard


def main():
    app = QApplication(sys.argv)

    splash = SplashScreen()
    splash.show()

    def open_dashboard():
        dashboard = Dashboard()
        dashboard.show()

        app.dashboard = dashboard
        splash.close()

    QTimer.singleShot(3500, open_dashboard)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()



