
from PySide6.QtWidgets import QWidget, QVBoxLayout
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure


class PriceChart(QWidget):

    def __init__(self, price_history=None, parent=None):
        super().__init__(parent)

        self.price_history = price_history or []

        self.figure = Figure(figsize=(8, 3), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

        self.draw_chart()

    def update_history(self, price_history):
        self.price_history = price_history or []
        self.draw_chart()

    def to_persian(self, value):
        return str(value).translate(
            str.maketrans(
                "0123456789,",
                "۰۱۲۳۴۵۶۷۸۹٬"
            )
        )

    def draw_chart(self):
        self.figure.clear()

        ax = self.figure.add_subplot(111)

        self.figure.patch.set_facecolor("#1B1E22")
        ax.set_facecolor("#1B1E22")

        if not self.price_history:

            ax.text(
                0.5, 0.5,
                "هنوز تاریخچه قیمتی ثبت نشده است",
                color="#D6B45C",
                fontsize=12,
                ha="center",
                va="center",
                transform=ax.transAxes
            )

            ax.set_xticks([])
            ax.set_yticks([])

        else:

            history = list(reversed(self.price_history))

            prices = [
                float(item.price_per_gram)
                for item in history
            ]

            times = [
                item.created_at.strftime("%H:%M")
                for item in history
            ]

            x_values = list(range(len(prices)))

            ax.plot(
                x_values,
                prices,
                color="#D6B45C",
                linewidth=2.5,
                marker="o",
                markersize=5
            )

            ax.fill_between(
                x_values,
                prices,
                min(prices),
                color="#D6B45C",
                alpha=0.10
            )

            ax.set_xticks(x_values)

            ax.set_xticklabels(
                [self.to_persian(t) for t in times]
            )

            ax.set_ylabel(
                "قیمت (تومان)",
                color="#D6B45C",
                fontsize=10
            )

            ax.grid(
                True,
                color="#383B40",
                linestyle="--",
                alpha=0.5
            )

            ax.tick_params(
                colors="#A5A7AC",
                labelsize=8
            )

            for spine in ax.spines.values():
                spine.set_color("#383B40")

            ax.yaxis.set_major_formatter(
                lambda value, position:
                self.to_persian(f"{value:,.0f}")
            )

        ax.set_title(
            "تاریخچه تغییرات قیمت طلا",
            color="#E4C477",
            fontsize=13,
            pad=15
        )

        self.figure.tight_layout()
        self.canvas.draw()

