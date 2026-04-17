from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from yolo_labeler.models.bbox import BoundingBox
from yolo_labeler.services import color_registry


class ObjectListPanel(QWidget):
    """Right-panel bottom section: list of bounding boxes in the current image."""

    object_selected = pyqtSignal(int)         # bbox index
    delete_requested = pyqtSignal(int)        # bbox index
    change_class_requested = pyqtSignal(int)  # bbox index
    add_requested = pyqtSignal()              # no args

    def __init__(self) -> None:
        super().__init__()
        self._num_classes = 0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        layout.addWidget(QLabel("Objects:"))

        self._list = QListWidget()
        self._list.currentRowChanged.connect(self._on_selection_changed)
        layout.addWidget(self._list)

        btn_layout = QHBoxLayout()
        
        self._add_btn = QPushButton("Add")
        self._add_btn.clicked.connect(self.add_requested.emit)
        self._add_btn.setEnabled(False)
        btn_layout.addWidget(self._add_btn)
        
        self._delete_btn = QPushButton("Delete")
        self._delete_btn.clicked.connect(self._on_delete)
        self._delete_btn.setEnabled(False)
        btn_layout.addWidget(self._delete_btn)

        self._change_class_btn = QPushButton("Change Class")
        self._change_class_btn.clicked.connect(self._on_change_class)
        self._change_class_btn.setEnabled(False)
        btn_layout.addWidget(self._change_class_btn)

        layout.addLayout(btn_layout)

        self._editing_enabled = False

    def set_bboxes(self, bboxes: list[BoundingBox], class_names: list[str]) -> None:
        """Populate the list with bounding boxes."""
        self._num_classes = len(class_names)
        self._list.blockSignals(True)
        self._list.clear()
        for bbox in bboxes:
            color = color_registry.get_color(bbox.class_index)
            px = QPixmap(12, 12)
            px.fill(color)
            name = class_names[bbox.class_index] if bbox.class_index < len(class_names) else str(bbox.class_index)
            text = f"{name}  [{bbox.x_min}, {bbox.y_min}, {bbox.width}, {bbox.height}]"
            item = QListWidgetItem(QIcon(px), text)
            self._list.addItem(item)
        self._list.blockSignals(False)

    def set_editing_enabled(self, enabled: bool) -> None:
        """Enable or disable editing buttons."""
        self._editing_enabled = enabled
        self._update_buttons()

    def select_object(self, index: int) -> None:
        """Programmatically select an object by index."""
        self._list.blockSignals(True)
        self._list.setCurrentRow(index)
        self._list.blockSignals(False)
        self._update_buttons()

    def _on_selection_changed(self, row: int) -> None:
        self._update_buttons()
        if row >= 0:
            self.object_selected.emit(row)

    def _update_buttons(self) -> None:
        has_selection = self._list.currentRow() >= 0
        self._add_btn.setEnabled(self._editing_enabled)
        self._change_class_btn.setEnabled(self._editing_enabled and has_selection and self._num_classes > 1)
        self._delete_btn.setEnabled(self._editing_enabled and has_selection)

    def _on_delete(self) -> None:
        row = self._list.currentRow()
        if row >= 0:
            self.delete_requested.emit(row)

    def _on_change_class(self) -> None:
        row = self._list.currentRow()
        if row >= 0:
            self.change_class_requested.emit(row)
