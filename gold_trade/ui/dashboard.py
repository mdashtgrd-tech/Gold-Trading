from decimal import Decimal, InvalidOperation
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QFrame,
    QGridLayout, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QInputDialog, QLineEdit
)
from sqlalchemy import select, func
from gold_trade.ui.price_chart import PriceChart
from gold_trade.database.connection import SessionLocal
from gold_trade.services.gold_price_service import GoldPriceService
from gold_trade.services.auth_service import RBACService, AuthService, AuthError
from gold_trade.services.trading_service import OrderService, AccountService, AuditService, UserService
from gold_trade.models.Wallet import Wallet
from gold_trade.models.Order import Order
from gold_trade.models.users import User
from gold_trade.models.RBAC import Role, UserRole, AuditLog


class Dashboard(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.is_admin = False
        self.setWindowTitle("سامانه معاملات طلا")
        self.resize(1500, 940)
        self.setMinimumSize(1180, 760)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.cards = {}
        self.setStyleSheet("""
            QWidget { background: #0B0E12; color: #E8E6E0; font-family: "Segoe UI", Tahoma; font-size: 10pt; }
            QFrame#sidebar { background: #101720; border: 1px solid #263342; border-radius: 20px; }
            QFrame#topbar { background: #111923; border: 1px solid #263342; border-radius: 16px; }
            QLabel#brand_subtitle { color: #78889A; font-size: 8pt; letter-spacing: 1px; }
            QLabel#eyebrow { color: #C4A65A; font-size: 9pt; font-weight: 700; }
            QLabel#user_pill { background: #202B37; color: #E8D7A7; border: 1px solid #364454; border-radius: 12px; padding: 9px 14px; }
            QLabel#brand { color: #E5C36B; font-size: 23px; font-weight: 800; padding: 8px 4px; }
            QLabel#page_title { color: #F4F0E7; font-size: 25px; font-weight: 800; padding: 5px 0; }
            QLabel#muted { color: #8993A1; font-size: 9pt; }
            QFrame#card { background: #151E28; border: 1px solid #2B3948; border-radius: 18px; }
            QFrame#card:hover { border: 1px solid #78643A; }
            QLabel#card_title { color: #A8B1BD; font-size: 10pt; }
            QLabel#card_value { color: #E7C66F; font-size: 24px; font-weight: 800; padding-top: 5px; }
            QLabel#section_title { color: #F1EEE7; font-size: 14pt; font-weight: 750; padding: 6px 2px; }
            QLabel#section_hint { color: #8290A0; font-size: 9pt; }
            QPushButton { background: #252D37; color: #E8D7A7; border: 1px solid #35404D; border-radius: 10px; padding: 11px 14px; font-weight: 600; }
            QPushButton:hover { background: #35404D; border: 1px solid #C6A653; }
            QPushButton:pressed { background: #1B222B; }
            QPushButton#navButton { background: transparent; color: #AEB8C5; border: 1px solid transparent; text-align: right; padding: 12px 14px; }
            QPushButton#navButton:hover { background: #202C39; color: #F0D78F; border: 1px solid #3A4B5D; }
            QPushButton#navButton:pressed { background: #2A3541; }
            QPushButton#adminActionButton { background: #202A35; color: #E6D39E; border: 1px solid #394858; border-radius: 10px; padding: 10px 12px; }
            QPushButton#adminActionButton:hover { background: #303D4A; border-color: #B89A53; }
            QPushButton#logoutButton { background: #2A2022; color: #E6A4A4; border: 1px solid #503337; }
            QPushButton#logoutButton:hover { background: #40282C; }
            QTableWidget { background: #141A22; alternate-background-color: #19212B; color: #E3E7EC; border: 1px solid #2B3541; border-radius: 12px; gridline-color: transparent; selection-background-color: #514426; selection-color: #FFF4D5; padding: 6px; }
            QTableWidget::item { padding: 11px 9px; border-bottom: 1px solid #252E39; }
            QTableWidget::item:selected { background: #514426; color: #FFF4D5; }
            QScrollBar:vertical { background: #111923; width: 10px; margin: 3px; border-radius: 5px; }
            QScrollBar::handle:vertical { background: #455364; min-height: 24px; border-radius: 5px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QHeaderView::section { background: #202833; color: #E3C36F; padding: 12px 8px; border: 0; font-weight: 700; }
            QLineEdit { background: #151B23; color: #F1F1EE; border: 1px solid #35404D; border-radius: 9px; padding: 10px; selection-background-color: #8C7135; }
        """)
        self._check_admin()
        self._build_ui()
        self.refresh_dashboard()
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_dashboard)
        self.refresh_timer.start(60000)

    def _check_admin(self):
        with SessionLocal() as db:
            self.is_admin = RBACService.has_permission(db, self.user.id, "dashboard.admin.read")

    @staticmethod
    def _persian(value):
        return str(value).translate(str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬"))

    def _card(self, key, title, initial="—", subtitle=""):
        frame = QFrame()
        frame.setObjectName("card")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(7)
        frame.setMinimumHeight(112)
        title_label = QLabel(title)
        title_label.setObjectName("card_title")
        value = QLabel(initial)
        value.setObjectName("card_value")
        note = QLabel(subtitle)
        note.setObjectName("muted")
        layout.addWidget(title_label)
        layout.addWidget(value)
        layout.addWidget(note)
        self.cards[key] = value
        return frame

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(18)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 20, 16, 18)
        side.setSpacing(8)
        brand = QLabel("تجارت طلا")
        brand.setObjectName("brand")
        brand.setAlignment(Qt.AlignmentFlag.AlignRight)
        side.addWidget(brand)
        brand_note = QLabel("GOLD TRADING PLATFORM")
        brand_note.setObjectName("brand_subtitle")
        side.addWidget(brand_note)
        side.addSpacing(22)
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #293746;")
        side.addWidget(divider)
        side.addSpacing(10)
        for text, callback in [
            ("داشبورد", self.refresh_dashboard),
            ("خرید طلا", lambda: self.create_order("buy")),
            ("فروش طلا", lambda: self.create_order("sell")),
            ("سفارش‌های من", self.show_my_orders),
            ("لغو سفارش انتخاب‌شده", self.cancel_selected_order),
            ("ویرایش پروفایل", self.edit_profile),
        ]:
            button = QPushButton(text)
            button.setObjectName("navButton")
            button.setMinimumHeight(44)
            button.clicked.connect(callback)
            side.addWidget(button)
        if self.is_admin:
            admin = QPushButton("مدیریت کاربران")
            admin.setObjectName("navButton")
            admin.setMinimumHeight(44)
            admin.clicked.connect(self.show_users)
            side.addWidget(admin)
            all_orders = QPushButton("همه سفارش‌ها")
            all_orders.setObjectName("navButton")
            all_orders.setMinimumHeight(44)
            all_orders.clicked.connect(self.show_all_orders)
            side.addWidget(all_orders)
        side.addStretch()
        logout = QPushButton("خروج")
        logout.setObjectName("logoutButton")
        logout.setMinimumHeight(44)
        logout.clicked.connect(self.close)
        side.addWidget(logout)
        root.addWidget(sidebar)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(16)
        header = QHBoxLayout()
        topbar = QFrame()
        topbar.setObjectName("topbar")
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(20, 13, 20, 13)
        title_stack = QVBoxLayout()
        eyebrow = QLabel("پنل مدیریتی" if self.is_admin else "پنل مشتری")
        eyebrow.setObjectName("eyebrow")
        title = QLabel("داشبورد مدیریت" if self.is_admin else "داشبورد کاربر")
        title.setObjectName("page_title")
        title_stack.addWidget(eyebrow)
        title_stack.addWidget(title)
        top_layout.addLayout(title_stack)
        top_layout.addStretch()
        welcome = QLabel(f"{self.user.full_name}  ·  @{self.user.username}")
        welcome.setObjectName("user_pill")
        top_layout.addWidget(welcome)
        layout.addWidget(topbar)

        grid = QGridLayout()
        grid.setSpacing(12)
        grid.addWidget(self._card("price", "قیمت هر گرم طلای ۱۸ عیار", "در حال دریافت...", "تومان"), 0, 0)
        if self.is_admin:
            grid.addWidget(self._card("users", "تعداد کاربران"), 0, 1)
            grid.addWidget(self._card("orders", "تعداد سفارش‌ها"), 0, 2)
            grid.addWidget(self._card("pending", "سفارش‌های در انتظار"), 0, 3)
        else:
            grid.addWidget(self._card("gold", "موجودی طلا", subtitle="گرم"), 0, 1)
            grid.addWidget(self._card("cash", "موجودی نقدی", subtitle="تومان"), 0, 2)
            grid.addWidget(self._card("asset", "ارزش تخمینی دارایی", subtitle="تومان"), 0, 3)
        layout.addLayout(grid)

        chart_frame = QFrame()
        chart_frame.setObjectName("card")
        chart_layout = QVBoxLayout(chart_frame)
        self.chart = PriceChart([])
        chart_layout.addWidget(self.chart)
        layout.addWidget(chart_frame, 2)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["شناسه", "نوع", "مقدار (گرم)", "قیمت هر گرم", "وضعیت"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setShowGrid(False)
        self.table.setMinimumHeight(220)
        orders_heading = QLabel("آخرین سفارش‌ها")
        orders_heading.setObjectName("section_title")
        layout.addWidget(orders_heading)
        self.table.setMinimumHeight(235)
        layout.addWidget(self.table, 2)
        self.admin_actions = QHBoxLayout()
        for caption, handler in [
            ("ایجاد کاربر", self.create_user),
            ("فعال/غیرفعال‌سازی", self.toggle_user),
            ("افزودن نقش", self.assign_user_role),
            ("حذف نقش", self.revoke_user_role),
            ("رد سفارش انتخاب‌شده", self.reject_selected_order),
            ("گزارش فعالیت‌ها", self.show_audit_logs),
        ]:
            action = QPushButton(caption)
            action.setObjectName("adminActionButton")
            action.setMinimumHeight(42)
            action.clicked.connect(handler)
            self.admin_actions.addWidget(action)
        layout.addLayout(self.admin_actions)
        if not self.is_admin:
            for index in range(self.admin_actions.count()):
                widget = self.admin_actions.itemAt(index).widget()
                if widget:
                    widget.hide()
        root.addWidget(content, 1)

    def refresh_dashboard(self):
        with SessionLocal() as db:
            try:
                GoldPriceService.sync_online_price(db)
            except Exception:
                pass
            latest = GoldPriceService.get_latest_price(db)
            history = list(reversed(GoldPriceService.get_price_history(db, 30)))
            price = Decimal(str(latest.price_per_gram)) if latest else None
            self.cards["price"].setText(self._persian(f"{price:,.0f}") if price else "ثبت نشده")
            self.chart.update_history(history)
            if self.is_admin:
                self.cards["users"].setText(self._persian(db.scalar(select(func.count(User.id))) or 0))
                self.cards["orders"].setText(self._persian(db.scalar(select(func.count(Order.id))) or 0))
                self.cards["pending"].setText(self._persian(db.scalar(select(func.count(Order.id)).where(Order.status == "pending")) or 0))
                orders = db.scalars(select(Order).order_by(Order.created_at.desc()).limit(10)).all()
            else:
                wallet = db.scalar(select(Wallet).where(Wallet.user_id == self.user.id))
                gold = Decimal(str(wallet.gold_balance)) if wallet else Decimal("0")
                cash = Decimal(str(wallet.toman_balance)) if wallet else Decimal("0")
                self.cards["gold"].setText(self._persian(f"{gold:,.3f}"))
                self.cards["cash"].setText(self._persian(f"{cash:,.0f}"))
                total = gold * price + cash if price is not None else None
                self.cards["asset"].setText(self._persian(f"{total:,.0f}") if total is not None else "نامشخص")
                orders = OrderService.list_own(db, self.user.id, 10)
            self._fill_orders(orders)

    def _fill_orders(self, orders):
        self.table.setRowCount(len(orders))
        labels = {"buy": "خرید", "sell": "فروش", "pending": "در انتظار", "completed": "تکمیل‌شده", "cancelled": "لغوشده", "rejected": "ردشده"}
        for row, order in enumerate(orders):
            values = [order.id, labels.get(order.order_type, order.order_type),
                      self._persian(f"{order.quantity:,.3f}"),
                      self._persian(f"{order.price_per_gram:,.0f}"),
                      labels.get(order.status, order.status)]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, col, item)

    def create_order(self, order_type):
        with SessionLocal() as db:
            if not RBACService.has_permission(db, self.user.id, "orders.create"):
                QMessageBox.warning(self, "عدم دسترسی", "مجوز ثبت سفارش ندارید.")
                return
            latest = GoldPriceService.get_latest_price(db)
            if latest is None:
                QMessageBox.warning(self, "قیمت ناموجود", "ابتدا قیمت معتبر طلا باید ثبت شود.")
                return
            quantity, ok = QInputDialog.getText(self, "ثبت سفارش", "مقدار طلا به گرم:")
            if not ok:
                return
            try:
                amount = Decimal(quantity.strip())
                if not amount.is_finite() or amount <= 0:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                QMessageBox.warning(self, "مقدار نامعتبر", "مقدار باید عددی مثبت باشد.")
                return
            try:
                OrderService.create_order(db, self.user.id, order_type, amount, latest.price_per_gram)
            except (ValueError, PermissionError) as error:
                QMessageBox.warning(self, "ثبت سفارش ناموفق", str(error))
                return
        QMessageBox.information(self, "ثبت سفارش", "سفارش با وضعیت «در انتظار» ثبت شد؛ موجودی کیف پول تغییر نکرده است.")
        self.refresh_dashboard()

    def show_my_orders(self):
        with SessionLocal() as db:
            try:
                orders = OrderService.list_own(db, self.user.id, 500)
            except PermissionError as error:
                QMessageBox.warning(self, "عدم دسترسی", str(error))
                return
            self._fill_orders(orders)

    def show_all_orders(self):
        if not self.is_admin:
            return
        with SessionLocal() as db:
            try:
                orders = OrderService.list_all(db, self.user.id)
            except PermissionError as error:
                QMessageBox.warning(self, "عدم دسترسی", str(error))
                return
            self._fill_orders(orders)
        term, ok = QInputDialog.getText(self, "جست‌وجوی سفارش", "شناسه، نوع یا وضعیت (خالی برای همه):")
        if ok and term.strip():
            value = term.strip().lower()
            filtered = [order for order in orders
                        if value in str(order.id) or value in order.order_type.lower()
                        or value in order.status.lower()]
            self._fill_orders(filtered)

    def show_users(self):
        if not self.is_admin:
            return
        with SessionLocal() as db:
            try:
                search_text, ok = QInputDialog.getText(self, "جست‌وجوی کاربران", "نام، نام کاربری یا ایمیل (خالی برای همه):")
                if not ok:
                    return
                users = UserService.list_for_admin(db, self.user.id, search_text=search_text)
            except PermissionError as error:
                QMessageBox.warning(self, "عدم دسترسی", str(error))
                return
            rows = []
            for user in users:
                roles = db.scalars(select(Role.name).join(UserRole, UserRole.role_id == Role.id).where(UserRole.user_id == user.id)).all()
                rows.append([user.id, user.full_name, user.username, user.email, "، ".join(roles), "فعال" if user.is_active else "غیرفعال"])
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["شناسه", "نام", "نام کاربری", "ایمیل", "نقش‌ها", "وضعیت"])
        self.table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))

    def _selected_user_id(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            QMessageBox.warning(self, "انتخاب کاربر", "ابتدا یک کاربر را از فهرست انتخاب کنید.")
            return None
        try:
            return int(self.table.item(row, 0).text())
        except ValueError:
            QMessageBox.warning(self, "انتخاب نامعتبر", "ابتدا جدول کاربران را باز کنید.")
            return None

    def create_user(self):
        if not self.is_admin:
            return
        full_name, ok = QInputDialog.getText(self, "کاربر جدید", "نام کامل:")
        if not ok: return
        username, ok = QInputDialog.getText(self, "کاربر جدید", "نام کاربری:")
        if not ok: return
        email, ok = QInputDialog.getText(self, "کاربر جدید", "ایمیل:")
        if not ok: return
        password, ok = QInputDialog.getText(self, "کاربر جدید", "رمز عبور (حداقل ۸ نویسه):", QLineEdit.EchoMode.Password)
        if not ok: return
        with SessionLocal() as db:
            try:
                UserService.create_by_admin(db, self.user.id, username, email, full_name, password)
                QMessageBox.information(self, "موفق", "کاربر جدید با نقش عادی ساخته شد.")
            except (AuthError, ValueError, PermissionError) as error:
                QMessageBox.warning(self, "خطا", str(error))
        self.show_users()

    def toggle_user(self):
        if not self.is_admin: return
        user_id = self._selected_user_id()
        if user_id is None: return
        if user_id == self.user.id:
            QMessageBox.warning(self, "محدودیت", "تغییر وضعیت حساب مدیر واردشده از این صفحه مجاز نیست.")
            return
        with SessionLocal() as db:
            target = db.get(User, user_id)
            if target is None:
                return
            try:
                AccountService.set_active(db, self.user.id, user_id, not target.is_active)
            except (ValueError, PermissionError) as error:
                QMessageBox.warning(self, "خطا", str(error))
                return
        self.show_users()

    def _change_role(self, revoke=False):
        if not self.is_admin: return
        user_id = self._selected_user_id()
        if user_id is None: return
        with SessionLocal() as db:
            roles = db.scalars(select(Role).order_by(Role.name)).all()
            choices = [f"{role.id} - {role.title} ({role.name})" for role in roles]
            if not choices:
                QMessageBox.warning(self, "نقش", "هیچ نقشی تعریف نشده است.")
                return
            choice, ok = QInputDialog.getItem(self, "مدیریت نقش", "نقش موردنظر:", choices, 0, False)
            if not ok: return
            role_id = int(choice.split(" - ", 1)[0])
            try:
                if revoke:
                    RBACService.revoke_role(db, self.user.id, user_id, role_id)
                else:
                    RBACService.assign_role(db, self.user.id, user_id, role_id)
                QMessageBox.information(self, "موفق", "تغییر نقش انجام شد.")
            except (AuthError, PermissionError) as error:
                QMessageBox.warning(self, "خطا", str(error))
        self.show_users()

    def assign_user_role(self):
        self._change_role(False)

    def revoke_user_role(self):
        self._change_role(True)


    def _selected_record_id(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            QMessageBox.warning(self, "انتخاب رکورد", "ابتدا یک ردیف را انتخاب کنید.")
            return None
        try:
            return int(self.table.item(row, 0).text())
        except ValueError:
            QMessageBox.warning(self, "انتخاب نامعتبر", "ابتدا جدول مربوط را باز کنید.")
            return None

    def cancel_selected_order(self):
        if self.is_admin:
            QMessageBox.information(self, "لغو سفارش", "این عملیات برای حساب کاربر عادی است.")
            return
        order_id = self._selected_record_id()
        if order_id is None:
            return
        with SessionLocal() as db:
            try:
                OrderService.cancel_own(db, self.user.id, order_id)
                QMessageBox.information(self, "موفق", "سفارش لغو شد.")
            except (ValueError, PermissionError) as error:
                QMessageBox.warning(self, "لغو ناموفق", str(error))
        self.refresh_dashboard()

    def reject_selected_order(self):
        if not self.is_admin:
            return
        order_id = self._selected_record_id()
        if order_id is None:
            return
        with SessionLocal() as db:
            try:
                OrderService.set_admin_status(db, self.user.id, order_id, "rejected")
                QMessageBox.information(self, "موفق", "سفارش رد شد؛ هیچ وجه یا موجودی جابه‌جا نشد.")
            except (ValueError, PermissionError) as error:
                QMessageBox.warning(self, "عملیات ناموفق", str(error))
        self.show_all_orders()

    def edit_profile(self):
        with SessionLocal() as db:
            current = db.get(User, self.user.id)
            if current is None or not current.is_active:
                QMessageBox.warning(self, "حساب", "حساب کاربری فعال نیست.")
                self.close()
                return
            name, ok = QInputDialog.getText(self, "ویرایش پروفایل", "نام کامل:", text=current.full_name)
            if not ok:
                return
            email, ok = QInputDialog.getText(self, "ویرایش پروفایل", "ایمیل:", text=current.email)
            if not ok:
                return
            try:
                AccountService.update_profile(db, self.user.id, name, email)
                self.user.full_name = name.strip()
                QMessageBox.information(self, "موفق", "پروفایل به‌روزرسانی شد.")
            except (ValueError, PermissionError) as error:
                QMessageBox.warning(self, "خطا", str(error))
        self.refresh_dashboard()

    def show_audit_logs(self):
        if not self.is_admin:
            return
        with SessionLocal() as db:
            try:
                logs = AuditService.list_for_admin(db, self.user.id, limit=200)
            except PermissionError as error:
                QMessageBox.warning(self, "عدم دسترسی", str(error))
                return
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["شناسه", "عامل", "رویداد", "موجودیت", "زمان"])
        self.table.setRowCount(len(logs))
        for row, log in enumerate(logs):
            values = [log.id, log.actor_user_id or "سیستم", log.action,
                      f"{log.entity_type or ''} #{log.entity_id or ''}", log.created_at]
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
