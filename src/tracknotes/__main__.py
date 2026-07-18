import sys

from PyQt6.QtWidgets import QApplication

from tracknotes.ui import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("tracknotes")
    app.setOrganizationName("tracknotes")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
