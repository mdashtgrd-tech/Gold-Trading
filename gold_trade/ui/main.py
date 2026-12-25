import sys
from PySide6.QtWidgets import QApplication, QMessageBox
from gold_trade.ui.auth_window import AuthWindow
from gold_trade.ui.dashboard import Dashboard


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("سامانه معاملات طلا")
    auth = AuthWindow()
    if auth.exec() != AuthWindow.DialogCode.Accepted or auth.user is None:
        return
    window = Dashboard(auth.user)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
