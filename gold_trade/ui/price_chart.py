from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator


class PriceChart(QWidget):
    """Dark trading-terminal style chart for the available gold-price history."""

    def __init__(self, price_history=None, parent=None):
        super().__init__(parent)
        self.price_history = price_history or []
        self.visible_points = 30
        self.figure = Figure(figsize=(10, 3.6), dpi=115)
        self.figure.patch.set_facecolor("#101B2A")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setStyleSheet("background: transparent;")
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 4, 8, 4)
        root.setSpacing(6)

        toolbar = QHBoxLayout()
        heading = QLabel("تحلیل روند قیمت")
        heading.setStyleSheet("color:#E9C36D;font-size:12pt;font-weight:900;")
        toolbar.addWidget(heading)
        toolbar.addStretch()
        self.status_label = QLabel("طلای ۱۸ عیار  ·  تومان / گرم")
        self.status_label.setStyleSheet("color:#8CA1B8;font-size:9pt;")
        toolbar.addWidget(self.status_label)
        root.addLayout(toolbar)

        ranges = QHBoxLayout()
        range_label = QLabel("نمایش تاریخچه:")
        range_label.setStyleSheet("color:#8195AA;font-size:9pt;")
        ranges.addWidget(range_label)
        self.range_buttons = []
        for label, count in [("۱۲ نقطه", 12), ("۳۰ نقطه", 30), ("همه", 100)]:
            button = QPushButton(label)
            button.setCheckable(True)
            button.setStyleSheet("""
                QPushButton { background:#17283A; color:#91A5BB; border:1px solid #2B4056;
                              border-radius:7px; padding:5px 12px; font-size:9pt; }
                QPushButton:checked { background:#244052; color:#E9C36D; border:1px solid #55C5D8; }
            """)
            button.clicked.connect(lambda checked=False, value=count: self.set_range(value))
            ranges.addWidget(button)
            self.range_buttons.append((count, button))
        self.range_buttons[1][1].setChecked(True)
        ranges.addStretch()
        root.addLayout(ranges)
        self.canvas.setMinimumHeight(245)
        root.addWidget(self.canvas, 1)
        self.draw_chart()

    def set_range(self, count):
        self.visible_points = count
        for value, button in self.range_buttons:
            button.setChecked(value == count)
        self.draw_chart()

    def update_history(self, price_history):
        self.price_history = price_history or []
        self.draw_chart()

    @staticmethod
    def to_persian(value):
        return str(value).translate(str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬"))

    def draw_chart(self):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        self.figure.patch.set_facecolor("#101B2A")
        ax.set_facecolor("#101B2A")
        history = list(reversed(self.price_history))
        if self.visible_points:
            history = history[-self.visible_points:]

        if not history:
            ax.text(
                0.5, 0.5, "هنوز تاریخچه قیمتی ثبت نشده است",
                color="#8CD9E2", fontsize=12, ha="center", va="center",
                transform=ax.transAxes
            )
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
        else:
            prices = [float(item.price_per_gram) for item in history]
            times = [item.created_at.strftime("%m/%d  %H:%M") for item in history]
            x_values = list(range(len(prices)))
            low, high = min(prices), max(prices)
            spread = high - low
            padding = spread * 0.24 if spread else max(abs(high) * 0.0015, 1)
            lower = low - padding
            upper = high + padding

            ax.fill_between(x_values, prices, lower, color="#37B9C9", alpha=0.16, zorder=1)
            ax.plot(
                x_values, prices, color="#55C5D8", linewidth=2.7,
                solid_capstyle="round", zorder=3
            )
            ax.scatter(
                x_values, prices, s=17, color="#B9F0F5",
                edgecolors="#101B2A", linewidths=0.7, zorder=4
            )
            ax.scatter(
                [x_values[-1]], [prices[-1]], s=58, color="#E9C36D",
                edgecolors="#FFF0C2", linewidths=1.0, zorder=5
            )
            ax.set_xlim(-0.4, max(len(x_values) - 0.6, 0.6))
            ax.set_ylim(lower, upper)
            step = max(1, len(x_values) // 5)
            ticks = x_values[::step]
            ax.set_xticks(ticks)
            ax.set_xticklabels(
                [self.to_persian(times[i]) for i in ticks],
                color="#8CA1B8", fontsize=8
            )
            ax.yaxis.set_major_formatter(
                FuncFormatter(lambda value, position: self.to_persian(f"{value:,.0f}"))
            )
            ax.yaxis.set_major_locator(MaxNLocator(5))
            ax.tick_params(axis="y", colors="#8CA1B8", labelsize=8, length=0, pad=9)
            ax.tick_params(axis="x", colors="#8CA1B8", length=0, pad=10)
            ax.grid(
                axis="y", color="#2A4056", linestyle=(0, (3, 5)),
                linewidth=0.75, alpha=0.8
            )
            ax.grid(axis="x", visible=False)
            for side in ("top", "right", "left"):
                ax.spines[side].set_visible(False)
            ax.spines["bottom"].set_color("#2A4056")

            latest = prices[-1]
            first = prices[0]
            change = latest - first
            change_pct = (change / first * 100) if first else 0
            sign = "+" if change >= 0 else ""
            self.status_label.setText(
                "آخرین قیمت: " + self.to_persian(f"{latest:,.0f}") +
                " تومان   ·   تغییر بازه: " +
                self.to_persian(f"{sign}{change_pct:.2f}") + "٪"
            )
            ax.annotate(
                self.to_persian(f"{latest:,.0f}"),
                xy=(x_values[-1], latest), xytext=(-10, 15),
                textcoords="offset points", ha="right", color="#F4D78F",
                fontsize=9, fontweight="bold",
                bbox={
                    "boxstyle": "round,pad=0.38", "fc": "#1B2C40",
                    "ec": "#55C5D8", "lw": 0.8
                }
            )

        ax.set_title(
            "روند تغییرات قیمت هر گرم طلای ۱۸ عیار",
            color="#DCE7F2", fontsize=10, fontweight="bold",
            loc="right", pad=12
        )
        self.figure.subplots_adjust(left=0.055, right=0.985, top=0.88, bottom=0.20)
        self.canvas.draw_idle()
