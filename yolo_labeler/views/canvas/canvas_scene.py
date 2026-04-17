from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QPen, QPixmap
from PyQt6.QtWidgets import (
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSceneMouseEvent,
)

from yolo_labeler.models.bbox import BoundingBox
from yolo_labeler.models.image_item import ImageItem
from yolo_labeler.services import color_registry
from yolo_labeler.views.canvas.bbox_item import BBoxItem


class CanvasScene(QGraphicsScene):
    """Scene holding the image and bounding box items."""

    bbox_drawn = pyqtSignal(QRectF)
    bbox_selected_signal = pyqtSignal(int)  # index of selected bbox
    bbox_double_clicked = pyqtSignal(int)   # index of double-clicked bbox
    bbox_moved_signal = pyqtSignal()        # emitted when a bbox is moved

    def __init__(self) -> None:
        super().__init__()
        self._pixmap_item: QGraphicsPixmapItem | None = None
        self._bbox_items: list[BBoxItem] = []
        self._drawing = False
        self._draw_mode = False
        self._draw_start: QPointF | None = None
        self._rubber_band: QGraphicsRectItem | None = None
        self._class_names: list[str] = ["object"]

    @property
    def bbox_items(self) -> list[BBoxItem]:
        return self._bbox_items

    def set_image(self, image_item: ImageItem, pixmap: QPixmap, class_names: list[str]) -> None:
        """Display an image and its bounding boxes."""
        self.clear()
        self._bbox_items.clear()
        self._class_names = class_names

        self._pixmap_item = self.addPixmap(pixmap)
        self._pixmap_item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self._pixmap_item.setZValue(-1)
        self.setSceneRect(QRectF(pixmap.rect().toRectF()))

        for i, bbox in enumerate(image_item.bboxes):
            color = color_registry.get_color(bbox.class_index)
            class_name = class_names[bbox.class_index] if bbox.class_index < len(class_names) else str(bbox.class_index)
            item = BBoxItem(bbox, color, class_name, i)
            item.on_moved_callback = self._on_bbox_moved
            self.addItem(item)
            self._bbox_items.append(item)

    def set_draw_mode(self, enabled: bool) -> None:
        """Enable or disable bbox drawing mode."""
        self._draw_mode = enabled

    def set_editable(self, editable: bool) -> None:
        """Enable or disable editing on all bbox items."""
        for item in self._bbox_items:
            item.set_editable(editable)

    def add_bbox_item(self, bbox: BoundingBox) -> BBoxItem:
        """Add a new bbox item to the scene."""
        index = len(self._bbox_items)
        color = color_registry.get_color(bbox.class_index)
        class_name = self._class_names[bbox.class_index] if bbox.class_index < len(self._class_names) else str(bbox.class_index)
        item = BBoxItem(bbox, color, class_name, index)
        item.on_moved_callback = self._on_bbox_moved
        self.addItem(item)
        self._bbox_items.append(item)
        return item

    def remove_bbox_item(self, index: int) -> None:
        """Remove a bbox item by index."""
        if 0 <= index < len(self._bbox_items):
            item = self._bbox_items.pop(index)
            self.removeItem(item)
            # Re-index remaining items
            for i, it in enumerate(self._bbox_items):
                it.index = i

    def selected_bbox_index(self) -> int | None:
        """Return the index of the currently selected bbox, or None."""
        for item in self._bbox_items:
            if item.isSelected():
                return item.index
        return None

    def select_bbox(self, index: int) -> None:
        """Programmatically select a bbox by index."""
        self.clearSelection()
        if 0 <= index < len(self._bbox_items):
            self._bbox_items[index].setSelected(True)

    def select_next_bbox(self) -> None:
        if not self._bbox_items:
            return
        current = self.selected_bbox_index()
        idx = 0 if current is None else (current + 1) % len(self._bbox_items)
        self.clearSelection()
        self._bbox_items[idx].setSelected(True)
        self.bbox_selected_signal.emit(idx)

    def select_prev_bbox(self) -> None:
        if not self._bbox_items:
            return
        current = self.selected_bbox_index()
        idx = len(self._bbox_items) - 1 if current is None else (current - 1) % len(self._bbox_items)
        self.clearSelection()
        self._bbox_items[idx].setSelected(True)
        self.bbox_selected_signal.emit(idx)

    def move_selected_bbox(self, dx: int, dy: int) -> bool:
        index = self.selected_bbox_index()
        if index is None:
            return False
        item = self._bbox_items[index]
        item.setPos(item.pos() + QPointF(dx, dy))
        item.sync_bbox_from_pos()
        return True

    def deselect_all(self) -> None:
        """Clear selection and notify."""
        self.clearSelection()
        self.bbox_selected_signal.emit(-1)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._draw_mode and event.button() == Qt.MouseButton.LeftButton:
            self._drawing = True
            self._draw_start = event.scenePos()
            self._rubber_band = QGraphicsRectItem()
            self._rubber_band.setPen(QPen(QColor(255, 255, 0), 2, Qt.PenStyle.DashLine))
            self._rubber_band.setBrush(QBrush(QColor(255, 255, 0, 30)))
            self.addItem(self._rubber_band)
            return

        super().mousePressEvent(event)

        # Emit selection signal
        index = self.selected_bbox_index()
        if index is not None:
            self.bbox_selected_signal.emit(index)
        else:
            self.bbox_selected_signal.emit(-1)

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._drawing and self._draw_start and self._rubber_band:
            rect = QRectF(self._draw_start, event.scenePos()).normalized()
            self._rubber_band.setRect(rect)
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._drawing and self._rubber_band:
            rect = self._rubber_band.rect()
            self.removeItem(self._rubber_band)
            self._rubber_band = None
            self._drawing = False
            self._draw_start = None

            # Only emit if rect has meaningful size
            if rect.width() > 5 and rect.height() > 5:
                self.bbox_drawn.emit(rect)
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        item = self.itemAt(event.scenePos(), self.views()[0].transform())
        if isinstance(item, BBoxItem):
            self.bbox_double_clicked.emit(item.index)
            return
        super().mouseDoubleClickEvent(event)

    def _on_bbox_moved(self, index: int) -> None:
        """Called when a bbox finished moving."""
        self.bbox_moved_signal.emit()
