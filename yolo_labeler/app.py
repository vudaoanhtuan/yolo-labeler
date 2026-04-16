from yolo_labeler.views.main_window import MainWindow


def create_main_window() -> MainWindow:
    window = MainWindow()
    window.setWindowTitle("YOLO Labeler")
    window.resize(1400, 900)
    return window
