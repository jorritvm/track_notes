"""Side-panel wizard for annotating press points one by one."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from tracknotes.models import CATEGORIES, CATEGORY_COLORS, PressPoint


def _swatch(color: str) -> QIcon:
    pixmap = QPixmap(12, 12)
    pixmap.fill(QColor(color))
    return QIcon(pixmap)


class AnnotationPanel(QWidget):
    saveClicked = pyqtSignal(str, str)  # category, comment
    skipClicked = pyqtSignal()
    backClicked = pyqtSignal()
    stopClicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        self.header = QLabel("")
        self.header.setStyleSheet("font-size: 15px; font-weight: bold;")
        layout.addWidget(self.header)

        self.detail = QLabel("")
        self.detail.setWordWrap(True)
        self.detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.detail)

        layout.addSpacing(8)
        layout.addWidget(QLabel("Category:"))
        self.category = QComboBox()
        for cat in CATEGORIES:
            self.category.addItem(_swatch(CATEGORY_COLORS[cat]), cat)
        layout.addWidget(self.category)

        layout.addWidget(QLabel("Comment:"))
        self.comment = QPlainTextEdit()
        self.comment.setPlaceholderText("e.g. overgrown in summer, fine in winter")
        self.comment.setTabChangesFocus(True)
        layout.addWidget(self.comment, 1)

        buttons = QHBoxLayout()
        self.back_btn = QPushButton("◀ Back")
        self.skip_btn = QPushButton("Skip")
        self.save_btn = QPushButton("Save && Next ▶")
        self.save_btn.setDefault(True)
        buttons.addWidget(self.back_btn)
        buttons.addWidget(self.skip_btn)
        buttons.addWidget(self.save_btn)
        layout.addLayout(buttons)

        self.stop_btn = QPushButton("Stop annotating")
        layout.addWidget(self.stop_btn)

        self.save_btn.clicked.connect(self._emit_save)
        self.skip_btn.clicked.connect(self.skipClicked)
        self.back_btn.clicked.connect(self.backClicked)
        self.stop_btn.clicked.connect(self.stopClicked)

    def _emit_save(self) -> None:
        self.saveClicked.emit(self.category.currentText(), self.comment.toPlainText().strip())

    def show_point(self, position: int, total: int, press: PressPoint) -> None:
        self.header.setText(f"Point {position} of {total}")
        self.detail.setText(
            f"Pressed at {press.time:%Y-%m-%d %H:%M:%S} UTC\n"
            f"({press.lat:.5f}, {press.lon:.5f})"
        )
        self.back_btn.setEnabled(position > 1)
        self.comment.clear()
        self.category.setCurrentIndex(0)
        self.comment.setFocus()
