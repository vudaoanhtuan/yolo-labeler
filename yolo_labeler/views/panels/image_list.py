from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from yolo_labeler.models.dataset import Dataset
from yolo_labeler.models.image_item import ImageItem


class ImageListPanel(QWidget):
    """Right-panel top section: scrollable list of all images."""

    image_selected = pyqtSignal(int)  # index into Dataset.images

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        layout.addWidget(QLabel("Images:"))

        self._list = QListWidget()
        self._list.currentRowChanged.connect(self._on_row_changed)
        layout.addWidget(self._list)

        self._dataset: Dataset | None = None
        self._viewed: set[int] = set()

    def set_dataset(self, dataset: Dataset) -> None:
        """Populate the list from a loaded dataset."""
        self._dataset = dataset
        self._viewed.clear()
        self._rebuild()

    def _rebuild(self) -> None:
        self._list.blockSignals(True)
        self._list.clear()
        if self._dataset:
            for img in self._dataset.images:
                item = self._make_item(img)
                self._list.addItem(item)
        self._list.blockSignals(False)

    _VIEWED_BG = QColor(230, 230, 230)

    def _make_item(self, img: ImageItem) -> QListWidgetItem:
        item = QListWidgetItem(img.name)
        if img.label_path.exists():
            px = QPixmap(8, 8)
            px.fill(QColor(60, 180, 75))  # green dot
            item.setIcon(QIcon(px))
        return item

    def _apply_viewed(self, index: int) -> None:
        item = self._list.item(index)
        if item:
            item.setBackground(self._VIEWED_BG)

    def select_image(self, index: int) -> None:
        """Programmatically select a row without emitting image_selected."""
        self._list.blockSignals(True)
        self._list.setCurrentRow(index)
        self._list.blockSignals(False)
        if index >= 0 and index not in self._viewed:
            self._viewed.add(index)
            self._apply_viewed(index)

    def refresh_indicators(self) -> None:
        """Re-check label file existence and update green dot icons."""
        if not self._dataset:
            return
        for i, img in enumerate(self._dataset.images):
            item = self._list.item(i)
            if item is None:
                continue
            if img.label_path.exists():
                px = QPixmap(8, 8)
                px.fill(QColor(60, 180, 75))
                item.setIcon(QIcon(px))
            else:
                item.setIcon(QIcon())  # clear icon

    def _on_row_changed(self, row: int) -> None:
        if row >= 0:
            self.image_selected.emit(row)
