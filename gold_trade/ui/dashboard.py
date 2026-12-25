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
from gold_trade.services.auth_service import RBACService
from gold_trade.models.Wallet import Wallet
from gold_trade.models.Order import Order
from gold_trade.models.users import User
from gold_trade.models.RBAC import Role, UserRole


class Dashboard(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.is_admin = False
        self.setWindowTitle("سامانه معاملات طلا")
        self.resize(1450, 900)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.cards = {}
        self.setStyleSheet("""
            QWidget { background:#111315; color:#EAEAEA; font-family:Tahoma; }
            QFrame#sidebar { background:#191B1F; border-left:1px solid #303238; }
            QLabel#brand { color:#D6B45C; font-size:22px; font-weight:bold; }
            QLabel#page_title { font-size:23px; font-weight:bold; }
            QLabel#muted { color:#92959B; font-size:12px; }
            QFrame#card { background:#1B1E22; border:1px solid #303238; border-radius:12px; }
            QLabel#card_title { color:#A5A7AC; font-size:13px; }
            QLabel#card_value { color:#E4C477; font-size:21px; font-weight:bold; }
            QPushButton { background:#292B30; color:#E4C477; border:0; border-radius:7px; padding:10px; }
            QPushButton:hover { background:#3a3427; }
            QTableWidget { background:#1B1E22; border:1px solid #303238; gridline-color:#303238; }
            QHeaderView::section { background:#22252A; color:#D6B45C; padding:9px; border:0; }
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
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)
        side = QVBoxLayout(sidebar)
        brand = QLabel("تجارت طلا")
        brand.setObjectName("brand")
        side.addWidget(brand)
        side.addSpacing(20)
        for text, callback in [
            ("داشبورد", self.refresh_dashboard),
            ("خرید طلا", lambda: self.create_order("buy")),
            ("فروش طلا", lambda: self.create_order("sell")),
            ("سفارش‌های من", self.show_my_orders),
        ]:
            button = QPushButton(text)
            button.clicked.connect(callback)
            side.addWidget(button)
        if self.is_admin:
            admin = QPushButton("مدیریت کاربران")
            admin.clicked.connect(self.show_users)
            side.addWidget(admin)
            all_orders = QPushButton("همه سفارش‌ها")
            all_orders.clicked.connect(self.show_all_orders)
            side.addWidget(all_orders)
        side.addStretch()
        logout = QPushButton("خروج")
        logout.clicked.connect(self.close)
        side.addWidget(logout)
        root.addWidget(side)

        content = QWidget()
        layout = QVBoxLayout(content)
        header = QHBoxLayout()
        title = QLabel("داشبورد مدیریت" if self.is_admin else "داشبورد کاربر")
        title.setObjectName("page_title")
        welcome = QLabel(f"{self.user.full_name}  |  {self.user.username}")
        welcome.setObjectName("muted")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(welcome)
        layout.addLayout(header)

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
        layout.addWidget(QLabel("آخرین سفارش‌ها"))
        layout.addWidget(self.table, 2)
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
                orders = db.scalars(select(Order).where(Order.user_id == self.user.id).order_by(Order.created_at.desc()).limit(10)).all()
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
            order = Order(user_id=self.user.id, order_type=order_type,
                          quantity=amount, price_per_gram=latest.price_per_gram, status="pending")
            db.add(order)
            db.commit()
        QMessageBox.information(self, "ثبت سفارش", "سفارش با موفقیت ثبت شد.")
        self.refresh_dashboard()

    def show_my_orders(self):
        self.refresh_dashboard()

    def show_all_orders(self):
        if not self.is_admin:
            return
        with SessionLocal() as db:
            orders = db.scalars(select(Order).order_by(Order.created_at.desc()).limit(500)).all()
            self._fill_orders(orders)

    def show_users(self):
        if not self.is_admin:
            return
        with SessionLocal() as db:
            users = db.scalars(select(User).order_by(User.created_at.desc()).limit(500)).all()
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
