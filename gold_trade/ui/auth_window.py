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
        self.setMinimumSize(560, 470)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setStyleSheet("""
            QDialog, QWidget { background: #080808; color: #F1EEE7; font-family: "Segoe UI", Tahoma; font-size: 10pt; }
            QTabWidget::pane { background: #111111; border: 1px solid #3B3020; border-radius: 13px; top: -1px; }
            QTabBar::tab { background: #0D0D0D; color: #8195AA; padding: 13px 30px; margin-left: 5px; border: 1px solid #3B3020; border-bottom: none; border-top-left-radius: 9px; border-top-right-radius: 9px; min-width: 90px; }
            QTabBar::tab:selected { background: #211A10; color: #E8B94F; border-color: #C99B3B; font-weight: 800; }
            QLineEdit { background: #0D0D0D; color: #F1F5F9; border: 1px solid #5A482B; border-radius: 8px; padding: 12px; min-height: 20px; selection-background-color: #7A5A27; }
            QLineEdit:focus { border: 1px solid #D6A843; }
            QPushButton { padding: 12px 16px; background: #D5AE5D; color: #111827; border: 0; border-radius: 8px; font-weight: 850; min-height: 22px; }
            QPushButton:hover { background: #E8C978; }
            QPushButton:pressed { background: #B88D3E; }
            QLabel { color: #DDE7F1; }
        """))
        tabs = QTabWidget()
        tabs.addTab(self._login_tab(), "ورود")
        tabs.addTab(self._register_tab(), "ثبت‌نام")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 24)
        layout.setSpacing(18)
        heading = QLabel("سامانه معاملات طلا")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet("font-size:28px;font-weight:900;color:#E8B94F;padding:16px 8px 3px")
        tagline = QLabel("MARKET TERMINAL  ·  سامانه هوشمند معاملات طلا")
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tagline.setStyleSheet("color:#8296AC;font-size:9pt;letter-spacing:1px;padding-bottom:10px")
        layout.addWidget(heading)
        layout.addWidget(tagline)
        layout.addWidget(tabs)

    def _login_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        form.setContentsMargins(24, 24, 24, 24)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(16)
        self.login_username = QLineEdit()
        self.login_username.setPlaceholderText("نام کاربری خود را وارد کنید")
        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText("رمز عبور")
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
        form.setContentsMargins(24, 24, 24, 24)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(13)
        self.reg_name = QLineEdit()
        self.reg_name.setPlaceholderText("نام و نام خانوادگی")
        self.reg_username = QLineEdit()
        self.reg_username.setPlaceholderText("یک نام کاربری انتخاب کنید")
        self.reg_email = QLineEdit()
        self.reg_email.setPlaceholderText("example@email.com")
        self.reg_password = QLineEdit()
        self.reg_password.setPlaceholderText("حداقل ۸ نویسه")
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
