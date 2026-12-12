import sys
from PyQt6.QtWidgets import QApplication
from logic import GradesEditorApp


def main() -> None:
    """Run the app."""
    application = QApplication(sys.argv)
    controller = GradesEditorApp()
    controller.start()
    sys.exit(application.exec())


if __name__ == "__main__":
    main()