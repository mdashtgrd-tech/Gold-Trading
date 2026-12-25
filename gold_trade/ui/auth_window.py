from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout,
    QHBoxLayout, QTabWidget, QMessageBox, QFormLayout
)
from gold_trade.database.connection import SessionLocal
from gold_trade.database.initialize import initialize_database
from gold_trade.services.auth_service import AuthService, AuthError


class AuthWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        initialize_database()
        self.user = None
        self.setWindowTitle("ورود به سامانه معاملات طلا")
        self.setMinimumWidth(420)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setStyleSheet("""
            QDialog, QWidget { background:#111315; color:#eeeeee; font-family:Tahoma; }
            QLineEdit { padding:10px; border:1px solid #444; border-radius:6px; background:#202328; }
            QPushButton { padding:11px; background:#b99545; color:#111; border:0; border-radius:6px; font-weight:bold; }
            QTabWidget::pane { border:1px solid #383838; }
        """)
        tabs = QTabWidget()
        tabs.addTab(self._login_tab(), "ورود")
        tabs.addTab(self._register_tab(), "ثبت‌نام")
        layout = QVBoxLayout(self)
        heading = QLabel("سامانه معاملات طلا")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet("font-size:22px;font-weight:bold;color:#e4c477;padding:16px")
        layout.addWidget(heading)
        layout.addWidget(tabs)

    def _login_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        self.login_username = QLineEdit()
        self.login_password = QLineEdit()
        self.login_password.setEchoMode(QLineEdit.EchoMode.Password)
        submit = QPushButton("ورود به حساب")
        submit.clicked.connect(self._login)
        form.addRow("نام کاربری", self.login_username)
        form.addRow("رمز عبور", self.login_password)
        form.addRow(submit)
        return page

    def _register_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        self.reg_name = QLineEdit()
        self.reg_username = QLineEdit()
        self.reg_email = QLineEdit()
        self.reg_password = QLineEdit()
        self.reg_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_repeat = QLineEdit()
        self.reg_repeat.setEchoMode(QLineEdit.EchoMode.Password)
        submit = QPushButton("ایجاد حساب کاربری")
        submit.clicked.connect(self._register)
        for label, field in [
            ("نام کامل", self.reg_name), ("نام کاربری", self.reg_username),
            ("ایمیل", self.reg_email), ("رمز عبور", self.reg_password),
            ("تکرار رمز", self.reg_repeat)
        ]:
            form.addRow(label, field)
        form.addRow(submit)
        return page

    def _login(self):
        db = SessionLocal()
        try:
            self.user = AuthService.login(db, self.login_username.text(), self.login_password.text())
            self.accept()
        except AuthError as error:
            QMessageBox.warning(self, "ورود ناموفق", str(error))
        finally:
            db.close()

    def _register(self):
        if self.reg_password.text() != self.reg_repeat.text():
            QMessageBox.warning(self, "خطای ثبت‌نام", "تکرار رمز عبور یکسان نیست.")
            return
        db = SessionLocal()
        try:
            AuthService.register(
                db, self.reg_username.text(), self.reg_email.text(),
                self.reg_name.text(), self.reg_password.text()
            )
            QMessageBox.information(self, "ثبت‌نام موفق", "حساب ساخته شد. اکنون وارد شوید.")
            self.reg_password.clear()
            self.reg_repeat.clear()
        except (AuthError, ValueError) as error:
            QMessageBox.warning(self, "ثبت‌نام ناموفق", str(error))
        finally:
            db.close()
