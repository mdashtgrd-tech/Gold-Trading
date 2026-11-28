
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QProgressBar
)


class SplashScreen(QWidget):
    def __init__(self):
        super().__init__()

        self.progress = 0

        self.setWindowTitle("Gold Trading")
        self.setFixedSize(600, 350)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )

        self.setStyleSheet("""
            QWidget {
                background-color: #111318;
                color: white;
            }

            QLabel#title {
                color: #D4AF37;
                font-size: 34px;
                font-weight: bold;
            }

            QLabel#subtitle {
                color: #A0A0A0;
                font-size: 13px;
            }

            QProgressBar {
                border: 1px solid #444;
                border-radius: 6px;
                background-color: #24262C;
                height: 12px;
                text-align: center;
            }

            QProgressBar::chunk {
                background-color: #D4AF37;
                border-radius: 5px;
            }
        """)

        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(18)

        title = QLabel("GOLD TRADING")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("Professional Gold Trading System")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.loading_text = QLabel("Initializing application...")
        self.loading_text.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedWidth(400)
        self.progress_bar.setTextVisible(False)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(25)
        layout.addWidget(self.loading_text)
        layout.addWidget(self.progress_bar)

        self.setLayout(layout)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_progress)
        self.timer.start(35)

    def update_progress(self):
        self.progress += 1
        self.progress_bar.setValue(self.progress)

        if self.progress < 30:
            self.loading_text.setText("Initializing application...")
        elif self.progress < 65:
            self.loading_text.setText("Loading system modules...")
        else:
            self.loading_text.setText("Preparing dashboard...")

        if self.progress >= 100:
            self.timer.stop()
