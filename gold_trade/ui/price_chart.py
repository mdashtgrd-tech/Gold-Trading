from PySide6.QtWidgets import QWidget, QVBoxLayout
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter


class PriceChart(QWidget):
    def __init__(self, price_history=None, parent=None):
        super().__init__(parent)
        self.price_history = price_history or []
        self.figure = Figure(figsize=(9, 3.2), dpi=110)
        self.figure.patch.set_facecolor("#151E28")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 8)
        layout.addWidget(self.canvas)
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
        self.figure.patch.set_facecolor("#151E28")
        ax.set_facecolor("#151E28")

        if not self.price_history:
            ax.text(
                0.5, 0.5, "هنوز تاریخچه قیمتی ثبت نشده است",
                color="#D9BD78", fontsize=12, ha="center", va="center",
                transform=ax.transAxes
            )
            ax.set_xticks([])
            ax.set_yticks([])
        else:
            history = list(reversed(self.price_history))
            prices = [float(item.price_per_gram) for item in history]
            times = [item.created_at.strftime("%H:%M") for item in history]
            x_values = list(range(len(prices)))

            ax.plot(
                x_values, prices, color="#E2BE69", linewidth=2.8,
                marker="o", markersize=4, markerfacecolor="#F4D991",
                markeredgecolor="#151E28", markeredgewidth=1.2, zorder=3
            )
            baseline = min(prices)
            spread = max(prices) - baseline
            padding = spread * 0.22 if spread else max(abs(baseline) * 0.002, 1)
            ax.fill_between(
                x_values, prices, baseline - padding,
                color="#D8B45F", alpha=0.12, zorder=2
            )
            ax.set_xlim(min(x_values), max(x_values) if len(x_values) > 1 else 1)
            ax.set_ylim(baseline - padding, max(prices) + padding)
            tick_step = max(1, len(x_values) // 6)
            ticks = x_values[::tick_step]
            ax.set_xticks(ticks)
            ax.set_xticklabels(
                [self.to_persian(times[i]) for i in ticks],
                color="#8F9CAB", fontsize=8
            )
            ax.yaxis.set_major_formatter(
                FuncFormatter(lambda value, position: self.to_persian(f"{value:,.0f}"))
            )
            ax.tick_params(axis="y", colors="#8F9CAB", labelsize=8, length=0, pad=9)
            ax.tick_params(axis="x", colors="#8F9CAB", length=0, pad=10)
            ax.grid(axis="y", color="#344252", linestyle=(0, (3, 5)), linewidth=0.7, alpha=0.75)
            ax.grid(axis="x", visible=False)
            for side in ("top", "right", "left"):
                ax.spines[side].set_visible(False)
            ax.spines["bottom"].set_color("#344252")
            ax.yaxis.set_major_locator(__import__("matplotlib").ticker.MaxNLocator(5))
            latest = prices[-1]
            ax.annotate(
                self.to_persian(f"{latest:,.0f}"),
                xy=(x_values[-1], latest), xytext=(-8, 14),
                textcoords="offset points", ha="right", color="#F1D58D",
                fontsize=9, fontweight="bold",
                bbox={"boxstyle": "round,pad=0.35", "fc": "#293342", "ec": "#8C7441", "lw": 0.8}
            )

        ax.set_title(
            "روند تغییرات قیمت طلای ۱۸ عیار",
            color="#E8D39B", fontsize=12, fontweight="bold", loc="right", pad=16
        )
        self.figure.subplots_adjust(left=0.04, right=0.98, top=0.84, bottom=0.22)
        self.canvas.draw_idle()
