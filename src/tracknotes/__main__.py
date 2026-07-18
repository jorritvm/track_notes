import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

import tracknotes
from tracknotes.ui import MainWindow

# Anchored on the package so the path also resolves inside a PyInstaller bundle.
ICON = Path(tracknotes.__file__).resolve().parent / "resources" / "icon.ico"


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("tracknotes")
    app.setOrganizationName("tracknotes")
    app.setWindowIcon(QIcon(str(ICON)))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
