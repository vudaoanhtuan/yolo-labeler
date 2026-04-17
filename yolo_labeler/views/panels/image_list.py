from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QHeaderView,
    QLabel,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from yolo_labeler.models.dataset import Dataset
from yolo_labeler.models.image_item import ImageItem


class ImageListPanel(QWidget):
    """Right-panel top section: scrollable list of all images."""

    image_selected = pyqtSignal(int)  # index into Dataset.images

    _VIEWED_BG    = QColor(230, 230, 230)
    _COLOR_NO_LABEL = QColor(160, 160, 160)
    _COLOR_HAS_LABEL = QColor(255, 200, 0)
    _COLOR_MODIFIED  = QColor(60, 180, 75)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        layout.addWidget(QLabel("Images:"))

        self._tree = QTreeWidget()
        self._tree.setColumnCount(3)
        self._tree.setHeaderLabels(["", "#", "Name"])
        self._tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self._tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self._tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self._tree.setColumnWidth(0, 20)
        self._tree.setColumnWidth(1, 40)
        self._tree.setRootIsDecorated(False)
        self._tree.currentItemChanged.connect(self._on_item_changed)
        layout.addWidget(self._tree)

        self._dataset: Dataset | None = None
        self._viewed: set[int] = set()

    def set_dataset(self, dataset: Dataset) -> None:
        self._dataset = dataset
        self._viewed.clear()
        self._rebuild()

    def _rebuild(self) -> None:
        self._tree.blockSignals(True)
        self._tree.clear()
        if self._dataset:
            for i, img in enumerate(self._dataset.images):
                self._tree.addTopLevelItem(self._make_item(img, i))
        self._tree.blockSignals(False)

    def _make_item(self, img: ImageItem, index: int) -> QTreeWidgetItem:
        item = QTreeWidgetItem(["", str(index + 1), img.name])
        item.setIcon(0, self._indicator_icon(img))
        item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return item

    def _indicator_icon(self, img: ImageItem) -> QIcon:
        if img.modified:
            color = self._COLOR_MODIFIED
        elif img.label_path.exists():
            color = self._COLOR_HAS_LABEL
        else:
            color = self._COLOR_NO_LABEL
        px = QPixmap(8, 8)
        px.fill(color)
        return QIcon(px)

    def _apply_viewed(self, index: int) -> None:
        item = self._tree.topLevelItem(index)
        if item:
            for col in range(self._tree.columnCount()):
                item.setBackground(col, self._VIEWED_BG)

    def select_image(self, index: int) -> None:
        self._tree.blockSignals(True)
        item = self._tree.topLevelItem(index)
        if item:
            self._tree.setCurrentItem(item)
        self._tree.blockSignals(False)
        if index >= 0 and index not in self._viewed:
            self._viewed.add(index)
            self._apply_viewed(index)

    def refresh_indicators(self) -> None:
        if not self._dataset:
            return
        for i, img in enumerate(self._dataset.images):
            item = self._tree.topLevelItem(i)
            if item:
                item.setIcon(0, self._indicator_icon(img))

    def _on_item_changed(self, current: QTreeWidgetItem | None, _previous) -> None:
        if current:
            row = self._tree.indexOfTopLevelItem(current)
            if row >= 0:
                self.image_selected.emit(row)
