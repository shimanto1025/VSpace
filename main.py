import sys

from PySide6.QtWidgets import QApplication

from app.styles import STYLE
from ui.main_window import MainWindow


def main():
    application = QApplication(sys.argv)
    application.setApplicationName("VSpace")
    application.setOrganizationName("VSpace")
    application.setStyle("Fusion")
    application.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
