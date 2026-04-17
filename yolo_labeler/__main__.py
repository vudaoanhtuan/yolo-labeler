import argparse
import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from yolo_labeler.app import create_main_window


def main() -> None:
    parser = argparse.ArgumentParser(description="YOLO Labeler")
    parser.add_argument("dataset", nargs="?", type=Path, help="Dataset directory to open")
    args, qt_args = parser.parse_known_args()

    app = QApplication([sys.argv[0]] + qt_args)
    window = create_main_window(dataset_path=args.dataset)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
