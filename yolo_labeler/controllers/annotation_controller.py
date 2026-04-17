from PyQt6.QtCore import QObject, QRectF, pyqtSignal

from yolo_labeler.models.bbox import BoundingBox
from yolo_labeler.models.dataset import Dataset
from yolo_labeler.models.image_item import ImageItem
from yolo_labeler.services.file_io import write_yolo_labels
from yolo_labeler.views.canvas.canvas_scene import CanvasScene
from yolo_labeler.views.dialogs.class_dialog import ClassDialog


class AnnotationController(QObject):
    """Orchestrates annotation operations: draw, move, delete, auto-save."""

    bboxes_updated = pyqtSignal()       # bbox list changed
    draw_mode_changed = pyqtSignal(bool)
    labels_saved = pyqtSignal()         # image list indicator needs refresh

    def __init__(self, scene: CanvasScene) -> None:
        super().__init__()
        self._scene = scene
        self._dataset: Dataset | None = None
        self._current_image: ImageItem | None = None
        self._img_width = 0
        self._img_height = 0
        self._annotation_mode = False
        self._last_class_index = 0

        self._scene.bbox_drawn.connect(self._on_bbox_drawn)
        self._scene.bbox_double_clicked.connect(self.change_class)
        self._scene.bbox_moved_signal.connect(self._on_bbox_moved)

    def set_dataset(self, dataset: Dataset) -> None:
        self._dataset = dataset

    def set_image(self, image_item: ImageItem, img_width: int, img_height: int) -> None:
        """Called when a new image is loaded."""
        self._current_image = image_item
        self._img_width = img_width
        self._img_height = img_height

    def set_annotation_mode(self, enabled: bool) -> None:
        self._annotation_mode = enabled
        self._scene.set_draw_mode(False)
        self.draw_mode_changed.emit(False)
        self._scene.set_editable(enabled)

    def select_next(self) -> None:
        self._scene.select_next_bbox()

    def select_prev(self) -> None:
        self._scene.select_prev_bbox()

    def move_selected(self, dx: int, dy: int) -> None:
        if not self._annotation_mode or not self._current_image:
            return
        if self._scene.move_selected_bbox(dx, dy):
            self._auto_save()

    def enter_draw_mode(self) -> None:
        """Enter bbox drawing mode (hotkey A)."""
        if self._annotation_mode and self._current_image:
            self._scene.deselect_all()
            self._scene.set_draw_mode(True)
            self.draw_mode_changed.emit(True)

    def exit_draw_mode(self) -> None:
        """Exit bbox drawing mode."""
        self._scene.set_draw_mode(False)
        self.draw_mode_changed.emit(False)

    def _on_bbox_drawn(self, rect: QRectF) -> None:
        """Handle a newly drawn bounding box rectangle."""
        if not self._current_image or not self._dataset:
            return

        # Exit draw mode after drawing
        self._scene.set_draw_mode(False)
        self.draw_mode_changed.emit(False)

        # Determine class index
        class_names = self._dataset.class_names
        if self._dataset.is_single_class:
            chosen_class = 0
        else:
            dialog = ClassDialog(class_names, default_index=self._last_class_index)
            dialog.exec()
            chosen_class = dialog.selected_class_index()
            if chosen_class is None:
                return  # user cancelled

        self._last_class_index = chosen_class

        # Build bbox in absolute pixel coords
        bbox = BoundingBox(
            class_index=chosen_class,
            x_min=int(rect.x()),
            y_min=int(rect.y()),
            x_max=int(rect.x() + rect.width()),
            y_max=int(rect.y() + rect.height()),
        )

        self._current_image.bboxes.append(bbox)
        item = self._scene.add_bbox_item(bbox)
        item.set_editable(True)
        self.bboxes_updated.emit()
        self._auto_save()

    def _on_bbox_moved(self) -> None:
        """Sync all moved items' pixel positions back to the model, then save."""
        for item in self._scene.bbox_items:
            item.sync_bbox_from_pos()
        self.bboxes_updated.emit()
        self._auto_save()

    def delete_selected(self) -> None:
        """Delete the currently selected bbox."""
        if not self._current_image or not self._annotation_mode:
            return

        index = self._scene.selected_bbox_index()
        if index is None:
            return

        self._current_image.bboxes.pop(index)
        self._scene.remove_bbox_item(index)
        self.bboxes_updated.emit()
        self._auto_save()

    def change_class(self, index: int) -> None:
        """Change the class of a bbox (double-click or object list button)."""
        if not self._current_image or not self._annotation_mode:
            return
        if index < 0 or index >= len(self._current_image.bboxes):
            return
        if not self._dataset:
            return

        class_names = self._dataset.class_names
        if self._dataset.is_single_class:
            return  # nothing to change in single-class mode

        dialog = ClassDialog(
            class_names,
            default_index=self._current_image.bboxes[index].class_index,
        )
        dialog.exec()
        new_index = dialog.selected_class_index()
        if new_index is None:
            return

        self._current_image.bboxes[index].class_index = new_index
        self._last_class_index = new_index
        self._refresh_scene()
        self.bboxes_updated.emit()
        self._auto_save()

    def _auto_save(self) -> None:
        """Write current image labels to disk."""
        if not self._current_image or not self._img_width or not self._img_height:
            return
        write_yolo_labels(
            self._current_image.label_path,
            self._current_image.bboxes,
            self._img_width,
            self._img_height,
        )
        self._current_image.modified = True
        self.labels_saved.emit()

    def _refresh_scene(self) -> None:
        """Rebuild bbox items from the current image model."""
        if not self._current_image:
            return
        for item in list(self._scene.bbox_items):
            self._scene.removeItem(item)
        self._scene._bbox_items.clear()

        for bbox in self._current_image.bboxes:
            item = self._scene.add_bbox_item(bbox)
            if self._annotation_mode:
                item.set_editable(True)
