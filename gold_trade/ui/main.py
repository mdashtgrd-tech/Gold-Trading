import sys
from PySide6.QtWidgets import QApplication
from gold_trade.ui.auth_window import AuthWindow
from gold_trade.ui.dashboard import Dashboard


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("سامانه معاملات طلا")
    app.setStyle("Fusion")
    # Closing the dashboard ends its event loop; the next iteration returns to login.
    while True:
        auth = AuthWindow()
        if auth.exec() != AuthWindow.DialogCode.Accepted or auth.user is None:
            break
        window = Dashboard(auth.user)
        window.show()
        app.exec()
        window.deleteLater()


if __name__ == "__main__":
    main()
