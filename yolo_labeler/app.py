from pathlib import Path

from yolo_labeler.views.main_window import MainWindow


def create_main_window(dataset_path: Path | None = None) -> MainWindow:
    window = MainWindow()
    window.setWindowTitle("YOLO Labeler")
    window.showMaximized()
    if dataset_path is not None:
        window._nav.open_dataset(dataset_path)
    return window
