from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QPixmap

from yolo_labeler.models.dataset import Dataset
from yolo_labeler.models.image_item import ImageItem
from yolo_labeler.services.dataset_scanner import scan_dataset
from yolo_labeler.services.file_io import read_yolo_labels


class NavigationController(QObject):
    """Controls dataset loading and image navigation."""

    image_changed = pyqtSignal(ImageItem, QPixmap)
    dataset_loaded = pyqtSignal(Dataset)

    def __init__(self) -> None:
        super().__init__()
        self._dataset: Dataset | None = None
        self._image_index = -1

    @property
    def dataset(self) -> Dataset | None:
        return self._dataset

    @property
    def image_index(self) -> int:
        return self._image_index

    def current_image(self) -> ImageItem | None:
        if not self._dataset or self._image_index < 0:
            return None
        return self._dataset.images[self._image_index]

    def open_dataset(self, root: Path) -> None:
        """Scan and load a dataset directory."""
        self._dataset = scan_dataset(root)
        self._image_index = -1
        self.dataset_loaded.emit(self._dataset)
        if self._dataset.images:
            self.go_to(0)

    def go_to(self, index: int) -> None:
        """Navigate to an image by index."""
        if not self._dataset:
            return
        if index < 0 or index >= len(self._dataset.images):
            return

        self._image_index = index
        img = self._dataset.images[index]
        pixmap = QPixmap(str(img.image_path))

        # Lazy-load labels
        if not img.labels_loaded:
            img.bboxes = read_yolo_labels(img.label_path, pixmap.width(), pixmap.height())
            img.labels_loaded = True

        self.image_changed.emit(img, pixmap)

    def reload(self) -> None:
        """Reset all label state and reload the current image."""
        if not self._dataset:
            return
        for img in self._dataset.images:
            img.labels_loaded = False
            img.modified = False
            img.bboxes = []
        if self._image_index >= 0:
            self.go_to(self._image_index)

    def go_next(self) -> None:
        if self._dataset and self._image_index < len(self._dataset.images) - 1:
            self.go_to(self._image_index + 1)

    def go_prev(self) -> None:
        if self._dataset and self._image_index > 0:
            self.go_to(self._image_index - 1)
