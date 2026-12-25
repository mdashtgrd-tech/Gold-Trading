from decimal import Decimal, InvalidOperation
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QFrame,
    QGridLayout, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QInputDialog, QLineEdit, QDialog, QDoubleSpinBox,
    QFormLayout, QDialogButtonBox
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
        self.resize(1580, 980)
        self.setMinimumSize(1240, 800)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.cards = {}
        self.setStyleSheet("""
            QWidget { background: #080D16; color: #E8EEF6; font-family: "Segoe UI", Tahoma; font-size: 10pt; }
            QFrame#sidebar { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #111D2D,stop:1 #0B1320); border: 1px solid #293B50; border-radius: 22px; }
            QFrame#topbar { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #142438,stop:0.65 #101B2A,stop:1 #172638); border: 1px solid #34485F; border-radius: 18px; }
            QLabel#brand_subtitle { color: #71869D; font-size: 8pt; letter-spacing: 1.8px; padding: 0 4px; }
            QLabel#brand { color: #F0CC78; font-size: 25px; font-weight: 950; padding: 5px 4px; }
            QLabel#brand_mark { color: #0C1724; background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #F5D98E,stop:1 #B88A3D); border-radius: 18px; font-size: 19px; font-weight: 950; min-width: 42px; max-width: 42px; min-height: 42px; max-height: 42px; }
            QLabel#nav_caption { color: #5F748B; font-size: 8pt; font-weight: 850; padding: 8px 9px 3px; letter-spacing: 1px; }
            QLabel#eyebrow { color: #63D0D9; font-size: 8pt; font-weight: 900; letter-spacing: 1.2px; }
            QLabel#user_pill { background: #1B2B40; color: #E7D7B3; border: 1px solid #3B5068; border-radius: 12px; padding: 11px 16px; font-weight: 700; }
            QLabel#page_title { color: #F7F8FA; font-size: 25px; font-weight: 900; padding: 3px 0; }
            QLabel#muted { color: #8195AA; font-size: 9pt; }
            QLabel#market_strip { background: #101E2D; color: #A7B9C9; border: 1px solid #2B4258; border-radius: 11px; padding: 11px 15px; font-size: 9pt; }
            QFrame#card { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #162538,stop:1 #101B29); border: 1px solid #30445A; border-radius: 18px; }
            QFrame#card:hover { border: 1px solid #D4AF62; background: #192B40; }
            QLabel#card_title { color: #A4B5C6; font-size: 9pt; font-weight: 750; }
            QLabel#card_value { color: #F0D18A; font-size: 25px; font-weight: 950; padding-top: 3px; }
            QLabel#card_note { color: #71879D; font-size: 8pt; }
            QLabel#card_mark { color: #E4C274; background: #26374A; border: 1px solid #40546A; border-radius: 10px; min-width: 30px; max-width: 30px; min-height: 30px; max-height: 30px; font-size: 13px; font-weight: 900; }
            QLabel#section_title { color: #F0F4F8; font-size: 14pt; font-weight: 900; padding: 7px 2px; }
            QLabel#section_hint { color: #7E91A8; font-size: 9pt; }
            QPushButton { background: #1B2C40; color: #DCE7F1; border: 1px solid #344B63; border-radius: 10px; padding: 11px 15px; font-weight: 750; }
            QPushButton:hover { background: #29415B; border: 1px solid #69D0D8; color: #FFFFFF; }
            QPushButton:pressed { background: #142338; }
            QPushButton#navButton { background: transparent; color: #A8B8C8; border: 1px solid transparent; text-align: right; padding: 12px 13px; border-radius: 10px; }
            QPushButton#navButton:hover { background: #1B2E43; color: #F0D18A; border: 1px solid #354E68; }
            QPushButton#navButton:pressed { background: #243B54; }
            QPushButton#adminActionButton { background: #1A2B3F; color: #E3C985; border: 1px solid #40556C; border-radius: 10px; padding: 10px 12px; }
            QPushButton#adminActionButton:hover { background: #29415A; border-color: #D0AA5B; }
            QPushButton#logoutButton { background: #2A202B; color: #E9AAB5; border: 1px solid #654050; border-radius: 10px; }
            QPushButton#logoutButton:hover { background: #402A39; }
            QTableWidget { background: #0D1927; alternate-background-color: #132337; color: #DCE6F0; border: 1px solid #2C4056; border-radius: 14px; gridline-color: transparent; selection-background-color: #2B4B64; selection-color: #FFFFFF; padding: 7px; }
            QTableWidget::item { padding: 12px 9px; border-bottom: 1px solid #1D3044; }
            QTableWidget::item:selected { background: #2B4B64; color: #FFFFFF; }
            QScrollBar:vertical { background: #0D1724; width: 9px; margin: 3px; border-radius: 4px; }
            QScrollBar::handle:vertical { background: #405A73; min-height: 28px; border-radius: 4px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QHeaderView::section { background: #1C3045; color: #EBCB80; padding: 13px 8px; border: 0; border-bottom: 1px solid #42586E; font-weight: 900; }
            QLineEdit { background: #0E1A29; color: #F1F5F9; border: 1px solid #344B63; border-radius: 10px; padding: 11px; selection-background-color: #45617D; }
            QLineEdit:focus { border: 1px solid #66D0D8; }
        """)
        self.setStyleSheet(self.styleSheet() + """
            QWidget { background:#0B0E11; color:#EAECEF; }
            QFrame#sidebar, QFrame#topbar { background:#161A1E; border:1px solid #2B3139; border-radius:14px; }
            QLabel#brand, QLabel#card_value { color:#F0B90B; }
            QLabel#brand_mark { background:#F0B90B; color:#0B0E11; border:0; border-radius:12px; }
            QLabel#brand_subtitle, QLabel#muted, QLabel#section_hint { color:#848E9C; }
            QLabel#page_title { color:#EAECEF; }
            QLabel#eyebrow { color:#F0B90B; }
            QLabel#user_pill { background:#1E2329; color:#EAECEF; border:1px solid #2B3139; }
            QLabel#market_strip, QLabel#marketHeading { background:#1E2329; color:#B7BDC6; border:1px solid #2B3139; border-radius:9px; padding:10px 13px; }
            QLabel#marketHeading { color:#F0B90B; font-weight:900; }
            QFrame#card { background:#161A1E; border:1px solid #2B3139; border-radius:12px; }
            QFrame#card:hover { background:#1E2329; border:1px solid #F0B90B; }
            QLabel#card_title { color:#B7BDC6; }
            QLabel#card_note { color:#848E9C; }
            QLabel#card_mark { background:#2B3139; color:#F0B90B; border:0; border-radius:8px; }
            QLabel#section_title { color:#EAECEF; font-size:13pt; font-weight:850; }
            QLabel#marketTag { color:#848E9C; background:#1E2329; border:1px solid #2B3139; border-radius:6px; padding:5px 8px; font-size:8pt; font-weight:800; }
            QFrame#tradePanel { background:#161A1E; border:1px solid #2B3139; border-radius:12px; }
            QLabel#tradeTitle { color:#EAECEF; font-size:16pt; font-weight:900; }
            QLabel#tradeSubtitle { color:#848E9C; font-size:9pt; }
            QLabel#tradePrice { color:#F0B90B; background:#1E2329; border:1px solid #2B3139; border-radius:9px; padding:13px 10px; font-size:18pt; font-weight:950; }
            QLabel#tradeNote { color:#848E9C; background:#1E2329; border:1px solid #2B3139; border-radius:8px; padding:10px; font-size:8pt; }
            QPushButton { background:#2B3139; color:#EAECEF; border:1px solid #3A4149; border-radius:8px; padding:10px 14px; font-weight:750; }
            QPushButton:hover { background:#3A4149; border:1px solid #F0B90B; color:#FFFFFF; }
            QPushButton#buyAction { background:#0ECB81; color:#0B0E11; border:0; font-size:11pt; font-weight:950; }
            QPushButton#buyAction:hover { background:#2AD69B; }
            QPushButton#sellAction { background:#F6465D; color:#FFFFFF; border:0; font-size:11pt; font-weight:950; }
            QPushButton#sellAction:hover { background:#FF6578; }
            QPushButton#navButton { background:transparent; color:#B7BDC6; border:1px solid transparent; }
            QPushButton#navButton:hover { background:#1E2329; color:#F0B90B; border:1px solid #2B3139; }
            QPushButton#logoutButton { background:#2A2025; color:#F6465D; border:1px solid #51313A; }
            QTableWidget { background:#0B0E11; alternate-background-color:#161A1E; color:#EAECEF; border:1px solid #2B3139; border-radius:10px; gridline-color:transparent; selection-background-color:#2B3139; selection-color:#FFFFFF; }
            QTableWidget::item { padding:9px 7px; border-bottom:1px solid #1E2329; }
            QHeaderView::section { background:#1E2329; color:#F0B90B; padding:11px 8px; border:0; border-bottom:1px solid #2B3139; font-weight:850; }
            QLineEdit, QDoubleSpinBox { background:#0B0E11; color:#EAECEF; border:1px solid #3A4149; border-radius:8px; padding:10px; }
            QLineEdit:focus, QDoubleSpinBox:focus { border:1px solid #F0B90B; }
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
        layout.setContentsMargins(19, 17, 19, 16)
        layout.setSpacing(8)
        frame.setMinimumHeight(138)
        top = QHBoxLayout()
        title_label = QLabel(title)
        title_label.setObjectName("card_title")
        mark = QLabel({"price":"₿", "gold":"Au", "cash":"₮", "asset":"◈",
                       "users":"♙", "orders":"▤", "pending":"◷"}.get(key, "◆"))
        mark.setObjectName("card_mark")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(title_label, 1)
        top.addWidget(mark)
        value = QLabel(initial)
        value.setObjectName("card_value")
        value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        note = QLabel(subtitle or "نمای کلی سامانه")
        note.setObjectName("card_note")
        rule = QFrame()
        rule.setFixedHeight(1)
        rule.setStyleSheet("background:#2A4055;border:0;")
        layout.addLayout(top)
        layout.addWidget(value)
        layout.addWidget(rule)
        layout.addWidget(note)
        self.cards[key] = value
        return frame

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(18)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(228)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(17, 21, 17, 18)
        side.setSpacing(9)
        brand_row = QHBoxLayout()
        brand_mark = QLabel("Au")
        brand_mark.setObjectName("brand_mark")
        brand_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_row.addWidget(brand_mark)
        brand = QLabel("تجارت طلا")
        brand.setObjectName("brand")
        brand.setAlignment(Qt.AlignmentFlag.AlignRight)
        brand_row.addWidget(brand, 1)
        side.addLayout(brand_row)
        brand_note = QLabel("GOLD TRADING PLATFORM")
        brand_note.setObjectName("brand_subtitle")
        side.addWidget(brand_note)
        side.addSpacing(22)
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #293746;")
        side.addWidget(divider)
        side.addSpacing(8)
        nav_caption = QLabel("بخش اصلی")
        nav_caption.setObjectName("nav_caption")
        side.addWidget(nav_caption)
        for text, callback in [
            ("داشبورد", self.refresh_dashboard),
            ("خرید طلا", lambda: self.create_order("buy")),
            ("فروش طلا", lambda: self.create_order("sell")),
            ("سفارش‌های من", self.show_my_orders),
            ("لغو سفارش انتخاب‌شده", self.cancel_selected_order),
            ("حسابداری و دارایی", self.show_accounting),
            ("ویرایش پروفایل", self.edit_profile),
        ]:
            button = QPushButton(text)
            button.setObjectName("navButton")
            button.setMinimumHeight(44)
            button.clicked.connect(callback)
            side.addWidget(button)
        if self.is_admin:
            admin_caption = QLabel("مدیریت سامانه")
            admin_caption.setObjectName("nav_caption")
            side.addWidget(admin_caption)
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
        layout.setSpacing(18)
        header = QHBoxLayout()
        topbar = QFrame()
        topbar.setObjectName("topbar")
        top_layout = QHBoxLayout(topbar)
        top_layout.setContentsMargins(23, 17, 23, 17)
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

        market_strip = QLabel("●  اتصال سامانه فعال     |     بازار: طلای ۱۸ عیار     |     بروزرسانی خودکار قیمت هر ۶۰ ثانیه     |     واحد مبالغ: تومان")
        market_strip.setObjectName("market_strip")
        layout.addWidget(market_strip)

        market_heading = QLabel("XAU / IRR     |     بازار طلای ۱۸ عیار     |     معاملات نقدی")
        market_heading.setObjectName("marketHeading")
        layout.addWidget(market_heading)

        grid = QGridLayout()
        grid.setSpacing(10)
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

        market_workspace = QHBoxLayout()
        market_workspace.setSpacing(12)

        chart_frame = QFrame()
        chart_frame.setObjectName("card")
        chart_layout = QVBoxLayout(chart_frame)
        chart_layout.setContentsMargins(15, 13, 15, 12)
        chart_layout.setSpacing(7)
        chart_header = QHBoxLayout()
        chart_caption = QLabel("نمودار قیمت")
        chart_caption.setObjectName("section_title")
        chart_header.addWidget(chart_caption)
        chart_header.addStretch()
        chart_tag = QLabel("18K GOLD / TOMAN")
        chart_tag.setObjectName("marketTag")
        chart_header.addWidget(chart_tag)
        chart_layout.addLayout(chart_header)
        self.chart = PriceChart([])
        chart_layout.addWidget(self.chart, 1)
        market_workspace.addWidget(chart_frame, 7)

        trade_panel = QFrame()
        trade_panel.setObjectName("tradePanel")
        trade_panel.setMinimumWidth(255)
        trade_panel.setMaximumWidth(330)
        trade_layout = QVBoxLayout(trade_panel)
        trade_layout.setContentsMargins(17, 17, 17, 17)
        trade_layout.setSpacing(12)

        trade_title = QLabel("پنل معامله")
        trade_title.setObjectName("tradeTitle")
        trade_layout.addWidget(trade_title)
        trade_subtitle = QLabel("ثبت سفارش خرید یا فروش طلا")
        trade_subtitle.setObjectName("tradeSubtitle")
        trade_layout.addWidget(trade_subtitle)

        current_price_caption = QLabel("قیمت لحظه‌ای هر گرم")
        current_price_caption.setObjectName("tradeSubtitle")
        trade_layout.addWidget(current_price_caption)
        self.trade_price_label = QLabel("در حال دریافت...")
        self.trade_price_label.setObjectName("tradePrice")
        self.trade_price_label.setWordWrap(True)
        trade_layout.addWidget(self.trade_price_label)

        trade_divider = QFrame()
        trade_divider.setFixedHeight(1)
        trade_divider.setStyleSheet("background:#2B3139;border:0;")
        trade_layout.addWidget(trade_divider)

        buy_button = QPushButton("خرید طلا")
        buy_button.setObjectName("buyAction")
        buy_button.setMinimumHeight(48)
        buy_button.clicked.connect(lambda: self.create_order("buy"))
        trade_layout.addWidget(buy_button)

        sell_button = QPushButton("فروش طلا")
        sell_button.setObjectName("sellAction")
        sell_button.setMinimumHeight(48)
        sell_button.clicked.connect(lambda: self.create_order("sell"))
        trade_layout.addWidget(sell_button)

        account_button = QPushButton("کیف پول و حسابداری")
        account_button.setMinimumHeight(44)
        account_button.clicked.connect(self.show_accounting)
        trade_layout.addWidget(account_button)

        trade_note = QLabel("برای ثبت سفارش، مقدار گرم و کارمزد را در فرم معامله وارد کنید. سفارش‌های ثبت‌شده تا زمان تسویه، موجودی را تغییر نمی‌دهند.")
        trade_note.setObjectName("tradeNote")
        trade_note.setWordWrap(True)
        trade_layout.addWidget(trade_note)
        trade_layout.addStretch(1)
        market_workspace.addWidget(trade_panel, 3)
        layout.addLayout(market_workspace, 3)

        orders_heading_row = QHBoxLayout()
        orders_heading = QLabel("سفارش‌های اخیر")
        orders_heading.setObjectName("section_title")
        orders_heading_row.addWidget(orders_heading)
        orders_heading_row.addStretch()
        orders_hint = QLabel("آخرین فعالیت‌های حساب")
        orders_hint.setObjectName("section_hint")
        orders_heading_row.addWidget(orders_hint)
        layout.addLayout(orders_heading_row)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["شناسه", "نوع", "مقدار (گرم)", "قیمت هر گرم", "وضعیت"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setMinimumHeight(190)
        self.table.verticalHeader().setDefaultSectionSize(39)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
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
            history = list(reversed(GoldPriceService.get_price_history(db, 100)))
            price = Decimal(str(latest.price_per_gram)) if latest else None
            self.cards["price"].setText(self._persian(f"{price:,.0f}") if price else "ثبت نشده")
            if hasattr(self, "trade_price_label"):
                self.trade_price_label.setText(self._persian(f"{price:,.0f}") + " تومان" if price else "قیمت ثبت نشده")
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
            price = Decimal(str(latest.price_per_gram))

        dialog = QDialog(self)
        dialog.setWindowTitle("ثبت سفارش خرید" if order_type == "buy" else "ثبت سفارش فروش")
        dialog.setMinimumWidth(430)
        dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        dialog.setStyleSheet("""
            QDialog { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #142438,stop:1 #09121E); color: #E7EDF5; }
            QLabel { color: #DCE7F2; }
            QLabel#priceValue { color: #F0D18A; font-size: 19px; font-weight: 950; background:#1C3045; border:1px solid #3B5269; border-radius:10px; padding:9px; }
            QLabel#totalValue { color: #83E1D2; font-size: 22px; font-weight: 950; background:#102C2C; border:1px solid #28665B; border-radius:12px; padding:14px; }
            QLabel#hint { color: #91A5BB; font-size: 9pt; background:#142235; border-radius:8px; padding:9px; }
            QDoubleSpinBox { background: #0D1928; color: #F7FAFC; border: 1px solid #3A526B; border-radius: 10px; padding: 11px; min-height:22px; }
            QDoubleSpinBox:focus { border:1px solid #68D1D8; }
            QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #F0D58F,stop:1 #B98C43); color: #111827; border: 0; border-radius: 10px; padding: 11px 20px; font-weight: 950; }
        """)
        layout = QVBoxLayout(dialog)
        title = QLabel("فرم حرفه‌ای خرید طلا" if order_type == "buy" else "فرم حرفه‌ای فروش طلا")
        title.setObjectName("page_title")
        title.setStyleSheet("font-size:18px;font-weight:900;color:#E9C36D;padding:8px;")
        layout.addWidget(title)
        form = QFormLayout()
        price_label = QLabel(self._persian(f"{price:,.0f}") + " تومان")
        price_label.setObjectName("priceValue")
        quantity = QDoubleSpinBox()
        quantity.setRange(0.001, 1000000)
        quantity.setDecimals(3)
        quantity.setSingleStep(0.1)
        quantity.setValue(1.0)
        quantity.setSuffix(" گرم")
        fee = QDoubleSpinBox()
        fee.setRange(0, 20)
        fee.setDecimals(2)
        fee.setValue(0)
        fee.setSuffix(" ٪")
        form.addRow("قیمت هر گرم طلای ۱۸ عیار", price_label)
        form.addRow("وزن طلا", quantity)
        form.addRow("کارمزد تخمینی", fee)
        layout.addLayout(form)
        total_label = QLabel()
        total_label.setObjectName("totalValue")
        total_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint = QLabel("این مبلغ برآورد سفارش است؛ با ثبت سفارش، موجودی کیف پول تغییر نمی‌کند.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        layout.addWidget(total_label)
        layout.addWidget(hint)

        def update_total(*_):
            gross = Decimal(str(quantity.value())) * price
            fee_amount = gross * Decimal(str(fee.value())) / Decimal("100")
            total = gross + fee_amount if order_type == "buy" else gross - fee_amount
            caption = "مبلغ برآوردی پرداخت" if order_type == "buy" else "مبلغ برآوردی دریافتی"
            total_label.setText(caption + "  ·  " + self._persian(f"{total:,.0f}") + " تومان")

        quantity.valueChanged.connect(update_total)
        fee.valueChanged.connect(update_total)
        update_total()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("ثبت سفارش")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("انصراف")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            with SessionLocal() as db:
                OrderService.create_order(db, self.user.id, order_type,
                                          Decimal(str(quantity.value())), price)
        except (ValueError, PermissionError) as error:
            QMessageBox.warning(self, "ثبت سفارش ناموفق", str(error))
            return
        QMessageBox.information(self, "ثبت سفارش", "سفارش با وضعیت «در انتظار» ثبت شد؛ هنوز تسویه یا جابه‌جایی موجودی انجام نشده است.")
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
            current_name, current_email = current.full_name, current.email

        dialog = QDialog(self)
        dialog.setWindowTitle("پروفایل و امنیت حساب")
        dialog.setMinimumWidth(500)
        dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        dialog.setStyleSheet("""
            QDialog { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #142438,stop:1 #09121E); color:#E7EDF5; }
            QLabel#heading { color:#F0D18A; font-size:21px; font-weight:950; padding:4px 0; }
            QLabel#hint { color:#91A5BB; font-size:9pt; background:#142235; border:1px solid #2B4056; border-radius:9px; padding:10px; }
            QLineEdit { background:#0D1928; color:#F1F5F9; border:1px solid #3A526B; border-radius:10px; padding:12px; min-height:20px; }
            QLineEdit:focus { border:1px solid #68D1D8; background:#122337; }
            QPushButton { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #F0D58F,stop:1 #B98C43); color:#111827; border:0; border-radius:10px; padding:11px 20px; font-weight:950; }
        """)
        layout = QVBoxLayout(dialog)
        heading = QLabel("اطلاعات حساب کاربری")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        hint = QLabel("نام و ایمیل خود را ویرایش کنید؛ برای تغییر رمز، رمز فعلی و رمز جدید را وارد کنید.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        form = QFormLayout()
        name_input = QLineEdit(current_name)
        email_input = QLineEdit(current_email)
        old_password = QLineEdit()
        old_password.setEchoMode(QLineEdit.EchoMode.Password)
        old_password.setPlaceholderText("رمز عبور فعلی")
        new_password = QLineEdit()
        new_password.setEchoMode(QLineEdit.EchoMode.Password)
        new_password.setPlaceholderText("حداقل ۸ نویسه")
        repeat_password = QLineEdit()
        repeat_password.setEchoMode(QLineEdit.EchoMode.Password)
        repeat_password.setPlaceholderText("تکرار رمز جدید")
        form.addRow("نام کامل", name_input)
        form.addRow("ایمیل", email_input)
        form.addRow("رمز فعلی", old_password)
        form.addRow("رمز جدید", new_password)
        form.addRow("تکرار رمز جدید", repeat_password)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("ذخیره تغییرات")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("انصراف")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            with SessionLocal() as db:
                current = db.get(User, self.user.id)
                if new_password.text() or old_password.text() or repeat_password.text():
                    if not old_password.text() or not AuthService.verify_password(old_password.text(), current.password_hash):
                        raise ValueError("رمز عبور فعلی صحیح نیست.")
                    if new_password.text() != repeat_password.text():
                        raise ValueError("تکرار رمز جدید یکسان نیست.")
                    new_hash = AuthService.hash_password(new_password.text())
                else:
                    new_hash = None
                AccountService.update_profile(db, self.user.id, name_input.text(), email_input.text())
                if new_hash:
                    current.password_hash = new_hash
                    db.commit()
                self.user.full_name = current.full_name
                self.user.email = current.email
        except (ValueError, PermissionError, AuthError) as error:
            QMessageBox.warning(self, "ذخیره ناموفق", str(error))
            return
        QMessageBox.information(self, "پروفایل", "اطلاعات حساب با موفقیت به‌روزرسانی شد.")
        self.refresh_dashboard()

    def show_accounting(self):
        with SessionLocal() as db:
            try:
                wallet = db.scalar(select(Wallet).where(Wallet.user_id == self.user.id))
                orders = db.scalars(
                    select(Order).where(Order.user_id == self.user.id)
                    .order_by(Order.created_at.desc()).limit(500)
                ).all()
                latest = GoldPriceService.get_latest_price(db)
            except PermissionError as error:
                QMessageBox.warning(self, "عدم دسترسی", str(error))
                return
            gold = Decimal(str(wallet.gold_balance)) if wallet else Decimal("0")
            cash = Decimal(str(wallet.toman_balance)) if wallet else Decimal("0")
            price = Decimal(str(latest.price_per_gram)) if latest else Decimal("0")
            asset_value = cash + gold * price
            completed = [item for item in orders if item.status == "completed"]
            pending = [item for item in orders if item.status == "pending"]

        dialog = QDialog(self)
        dialog.setWindowTitle("حسابداری، دارایی و گردش معاملات")
        dialog.resize(1120, 740)
        dialog.setMinimumSize(900, 600)
        dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        dialog.setStyleSheet("""
            QDialog { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #111F30,stop:1 #080F19); color:#E7EDF5; }
            QLabel#title { color:#F0D18A; font-size:23px; font-weight:950; padding:4px 0; }
            QLabel#subtitle { color:#91A5BB; font-size:9pt; padding-bottom:5px; }
            QFrame#metric { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1A2C40,stop:1 #111D2B); border:1px solid #3B5067; border-radius:16px; }
            QLabel#metricTitle { color:#A4B5C6; font-size:9pt; font-weight:750; }
            QLabel#metricValue { color:#F0D18A; font-size:20px; font-weight:950; }
            QLabel#note { color:#E4CA8E; background:#242219; border:1px solid #655333; border-radius:11px; padding:12px; }
            QTableWidget { background:#0D1927; alternate-background-color:#142438; color:#DCE6F0; border:1px solid #30465A; border-radius:13px; gridline-color:transparent; }
            QTableWidget::item { padding:10px; border-bottom:1px solid #203348; }
            QHeaderView::section { background:#1D3248; color:#EBCB80; padding:12px; border:0; font-weight:900; }
            QPushButton { background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #F0D58F,stop:1 #B98C43); color:#111827; border:0; border-radius:10px; padding:11px 20px; font-weight:950; }
        """)
        layout = QVBoxLayout(dialog)
        heading = QLabel("نمای کلی دارایی و حساب")
        heading.setObjectName("title")
        layout.addWidget(heading)
        subtitle = QLabel("موجودی فعلی کیف پول، ارزش برآوردی دارایی و سابقه سفارش‌های شما")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)

        metrics = QGridLayout()
        metrics.setSpacing(12)
        tiles = [
            ("موجودی طلا", self._persian(f"{gold:,.3f}") + " گرم"),
            ("موجودی نقدی", self._persian(f"{cash:,.0f}") + " تومان"),
            ("قیمت روز هر گرم", self._persian(f"{price:,.0f}") + " تومان"),
            ("ارزش کل برآوردی", self._persian(f"{asset_value:,.0f}") + " تومان"),
        ]
        for index, (caption, value) in enumerate(tiles):
            tile = QFrame()
            tile.setObjectName("metric")
            tile_layout = QVBoxLayout(tile)
            tile_layout.setContentsMargins(16,14,16,14)
            label = QLabel(caption)
            label.setObjectName("metricTitle")
            amount = QLabel(value)
            amount.setObjectName("metricValue")
            amount.setWordWrap(True)
            tile_layout.addWidget(label)
            tile_layout.addWidget(amount)
            metrics.addWidget(tile, 0, index)
        layout.addLayout(metrics)

        note = QLabel(
            "ارزش کل = موجودی نقدی + وزن طلای کیف پول × قیمت فعلی هر گرم. "
            "سفارش‌های در انتظار در موجودی لحاظ نشده‌اند؛ تا زمانی که تسویه واقعی پیاده‌سازی نشود، "
            "سفارش ثبت‌شده به‌تنهایی موجودی طلا یا پول را تغییر نمی‌دهد."
        )
        note.setObjectName("note")
        note.setWordWrap(True)
        layout.addWidget(note)

        section = QLabel("تاریخچه خرید و فروش و وضعیت سفارش‌ها")
        section.setStyleSheet("color:#EAF0F7;font-size:13pt;font-weight:850;padding:7px 2px;")
        layout.addWidget(section)
        table = QTableWidget(0, 7)
        table.setHorizontalHeaderLabels(["شناسه", "نوع معامله", "وزن (گرم)", "قیمت هر گرم", "مبلغ اسمی", "وضعیت", "تاریخ ثبت"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setRowCount(len(orders))
        labels = {"buy":"خرید", "sell":"فروش", "pending":"در انتظار", "completed":"تسویه‌شده", "cancelled":"لغوشده", "rejected":"ردشده"}
        for row, order in enumerate(orders):
            gross = Decimal(str(order.quantity)) * Decimal(str(order.price_per_gram))
            values = [
                self._persian(order.id),
                labels.get(order.order_type, order.order_type),
                self._persian(f"{order.quantity:,.3f}"),
                self._persian(f"{order.price_per_gram:,.0f}"),
                self._persian(f"{gross:,.0f}"),
                labels.get(order.status, order.status),
                self._persian(order.created_at.strftime("%Y/%m/%d %H:%M")) if order.created_at else "—",
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                table.setItem(row, col, item)
        table.setMinimumHeight(300)
        layout.addWidget(table, 1)
        footer = QLabel(
            f"تعداد سفارش‌های تسویه‌شده: {self._persian(len(completed))}   |   "
            f"سفارش‌های در انتظار: {self._persian(len(pending))}"
        )
        footer.setStyleSheet("color:#91A5BB;padding:5px;")
        layout.addWidget(footer)
        close_button = QPushButton("بستن")
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)
        dialog.exec()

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
