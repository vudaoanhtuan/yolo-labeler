from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from yolo_labeler.services import color_registry


class ClassDialog(QDialog):
    """Prompt the user to select a class for a new or reclassified bbox.

    Defaults to `default_index` so repeat-labeling of the same class
    requires only pressing Enter.
    """

    def __init__(
        self,
        class_names: list[str],
        default_index: int = 0,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Select Class")
        self.resize(260, 300)
        self._selected_index: int | None = None

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Choose a class:"))

        self._list = QListWidget()
        for i, name in enumerate(class_names):
            color = color_registry.get_color(i)
            px = QPixmap(16, 16)
            px.fill(color)
            item = QListWidgetItem(QIcon(px), name)
            item.setData(Qt.ItemDataRole.UserRole, i)
            self._list.addItem(item)

        # Pre-select the default class
        self._list.setCurrentRow(default_index)
        self._list.setFocus()
        self._list.itemDoubleClicked.connect(self._on_double_click)
        layout.addWidget(self._list)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_double_click(self, item: QListWidgetItem) -> None:
        self._selected_index = item.data(Qt.ItemDataRole.UserRole)
        self.accept()

    def selected_class_index(self) -> int | None:
        """Returns None if cancelled, otherwise the chosen class index."""
        if self.result() != QDialog.DialogCode.Accepted:
            return None
        if self._selected_index is not None:
            return self._selected_index
        items = self._list.selectedItems()
        if items:
            return items[0].data(Qt.ItemDataRole.UserRole)
        return None
