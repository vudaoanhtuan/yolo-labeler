import argparse
import sys
from pathlib import Path

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from yolo_labeler.app import create_main_window

_ICONS_DIR = Path(__file__).parent.parent / "icons"


def _app_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 32, 48, 64, 128, 256, 512):
        png = _ICONS_DIR / f"icon_{size}.png"
        if png.exists():
            icon.addFile(str(png), QSize(size, size))
    if icon.isNull():
        svg = _ICONS_DIR / "icon.svg"
        if svg.exists():
            icon = QIcon(str(svg))
    return icon


def main() -> None:
    parser = argparse.ArgumentParser(description="YOLO Labeler")
    parser.add_argument("dataset", nargs="?", type=Path, help="Dataset directory to open")
    args, qt_args = parser.parse_known_args()

    app = QApplication([sys.argv[0]] + qt_args)
    app.setWindowIcon(_app_icon())
    window = create_main_window(dataset_path=args.dataset)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
