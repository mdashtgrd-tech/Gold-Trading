
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame,
    QGridLayout, QTableWidget,
    QTableWidgetItem, QHeaderView
)

from gold_trade.ui.price_chart import PriceChart
from gold_trade.database.connection import SessionLocal
from gold_trade.services.gold_price_service import GoldPriceService


class Dashboard(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("سامانه معاملات طلا")
        self.resize(1450, 900)

        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        self.price_value_label = None
        self.chart = None

        self.setStyleSheet("""
            QWidget {
                background-color: #111315;
                color: #EAEAEA;
                font-family: Tahoma;
            }

            QFrame#sidebar {
                background-color: #191B1F;
                border-left: 1px solid #303238;
            }

            QLabel#brand {
                color: #D6B45C;
                font-size: 22px;
                font-weight: bold;
            }

            QLabel#page_title {
                font-size: 24px;
                font-weight: bold;
            }

            QLabel#muted {
                color: #92959B;
                font-size: 12px;
            }

            QFrame#card {
                background-color: #1B1E22;
                border: 1px solid #303238;
                border-radius: 12px;
            }

            QLabel#card_title {
                color: #A5A7AC;
                font-size: 13px;
            }

            QLabel#card_value {
                color: #E4C477;
                font-size: 22px;
                font-weight: bold;
            }

            QPushButton#nav {
                background-color: transparent;
                color: #B9BBC0;
                border: none;
                border-radius: 7px;
                padding: 13px;
                text-align: right;
                font-size: 14px;
            }

            QPushButton#nav:hover {
                background-color: #292B30;
                color: #E4C477;
            }

            QPushButton#active {
                background-color: #332D20;
                color: #E4C477;
                border: none;
                border-radius: 7px;
                padding: 13px;
                text-align: right;
                font-size: 14px;
            }

            QTableWidget {
                background-color: #1B1E22;
                border: 1px solid #303238;
                border-radius: 8px;
                gridline-color: #303238;
                selection-background-color: #332D20;
            }

            QHeaderView::section {
                background-color: #22252A;
                color: #D6B45C;
                padding: 10px;
                border: none;
            }

            QTableWidget::item {
                padding: 8px;
            }
        """)

        self.setup_ui()

        # به‌روزرسانی اولیه قیمت و نمودار
        self.refresh_dashboard()

        # بررسی قیمت جدید هر ۶۰ ثانیه
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(
            self.refresh_dashboard
        )
        self.refresh_timer.start(60000)

    def to_persian(self, value):
        return str(value).translate(
            str.maketrans(
                "0123456789,",
                "۰۱۲۳۴۵۶۷۸۹٬"
            )
        )

    def create_card(self, title, value, subtitle, price_card=False):

        card = QFrame()
        card.setObjectName("card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)

        title_label = QLabel(title)
        title_label.setObjectName("card_title")

        value_label = QLabel(value)
        value_label.setObjectName("card_value")

        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("muted")

        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addWidget(subtitle_label)

        if price_card:
            self.price_value_label = value_label

        return card

    def get_price_history(self, db):

        return GoldPriceService.get_price_history(
            db,
            limit=30
        )

    def refresh_dashboard(self):

        db = SessionLocal()

        try:
            try:
                price, saved = GoldPriceService.sync_online_price(db)

                if saved:
                    print("قیمت جدید ذخیره شد:", price.price_per_gram)

            except Exception as error:
                print("خطا در دریافت قیمت آنلاین:", error)

            latest_price = GoldPriceService.get_latest_price(db)
            history = self.get_price_history(db)

            if latest_price is not None:
                formatted_price = f"{latest_price.price_per_gram:,.0f}"
                self.price_value_label.setText(
                    self.to_persian(formatted_price) + " تومان"
                )
            else:
                self.price_value_label.setText("ثبت نشده")

            self.chart.update_history(history)

        except Exception as error:
            print("خطا در به‌روزرسانی داشبورد:", error)

        finally:
            db.close()

    def setup_ui(self):

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # نوار کناری

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)

        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(18, 25, 18, 20)
        side_layout.setSpacing(12)

        brand = QLabel("تجارت طلا")
        brand.setObjectName("brand")

        side_layout.addWidget(brand)
        side_layout.addSpacing(30)

        menu_items = [
            "داشبورد",
            "خرید طلا",
            "فروش طلا",
            "کیف پول",
            "سفارش‌ها",
            "تراکنش‌ها",
            "گزارش‌ها",
            "تنظیمات"
        ]

        for index, item in enumerate(menu_items):

            button = QPushButton(item)

            if index == 0:
                button.setObjectName("active")
            else:
                button.setObjectName("nav")

            side_layout.addWidget(button)

        side_layout.addStretch()

        version = QLabel("نسخه ۱.۰")
        version.setObjectName("muted")

        side_layout.addWidget(version)

        # بخش اصلی

        content = QWidget()

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(30, 25, 30, 25)
        content_layout.setSpacing(20)

        # سربرگ

        header = QHBoxLayout()

        title = QLabel("داشبورد")
        title.setObjectName("page_title")

        user = QLabel("مدیر سیستم")
        user.setObjectName("muted")

        header.addWidget(title)
        header.addStretch()
        header.addWidget(user)

        content_layout.addLayout(header)

        # کارت‌ها

        cards = QGridLayout()
        cards.setSpacing(15)

        cards.addWidget(
            self.create_card(
                "قیمت هر گرم طلا",
                "در حال دریافت...",
                "قیمت آنلاین طلای ۱۸ عیار",
                price_card=True
            ), 0, 0
        )

        cards.addWidget(
            self.create_card(
                "موجودی طلا",
                "۱۲۵.۵۰۰ گرم",
                "موجودی قابل استفاده"
            ), 0, 1
        )

        cards.addWidget(
            self.create_card(
                "موجودی نقدی",
                "۸۵,۰۰۰,۰۰۰ تومان",
                "موجودی کیف پول"
            ), 0, 2
        )

        cards.addWidget(
            self.create_card(
                "ارزش کل دارایی",
                "۱,۰۷۰,۰۰۰,۰۰۰ تومان",
                "ارزش تخمینی دارایی"
            ), 0, 3
        )

        content_layout.addLayout(cards)

        # نمودار

        chart_card = QFrame()
        chart_card.setObjectName("card")
        chart_card.setMinimumHeight(300)

        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(18, 15, 18, 15)

        chart_title = QLabel("نمودار تغییرات قیمت طلا")
        chart_title.setObjectName("page_title")

        self.chart = PriceChart([])
        self.chart.setMinimumHeight(280)

        chart_layout.addWidget(chart_title)
        chart_layout.addWidget(self.chart, 1)

        content_layout.addWidget(chart_card, 3)

        # جدول معاملات

        table_title = QLabel("آخرین معاملات")
        table_title.setObjectName("page_title")

        content_layout.addWidget(table_title)

        table = QTableWidget(4, 4)

        table.setHorizontalHeaderLabels([
            "نوع معامله",
            "مقدار",
            "قیمت",
            "وضعیت"
        ])

        data = [
            ["خرید", "۲.۵۰۰ گرم", "۷,۸۰۰,۰۰۰ تومان", "تکمیل شده"],
            ["فروش", "۱.۲۰۰ گرم", "۷,۸۲۰,۰۰۰ تومان", "تکمیل شده"],
            ["خرید", "۵.۰۰۰ گرم", "۷,۷۵۰,۰۰۰ تومان", "در انتظار"],
            ["خرید", "۱.۰۰۰ گرم", "۷,۷۹۰,۰۰۰ تومان", "تکمیل شده"]
        ]

        for row, values in enumerate(data):

            for column, value in enumerate(values):

                item = QTableWidgetItem(value)

                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                table.setItem(row, column, item)

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        table.verticalHeader().setVisible(False)
        table.setMinimumHeight(190)

        content_layout.addWidget(table, 2)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(content)




