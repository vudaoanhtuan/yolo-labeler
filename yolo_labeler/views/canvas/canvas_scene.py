from PyQt6 import sip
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


def _cursor_for_resize_mode(mode: str) -> Qt.CursorShape:
    if mode in ("top_left", "bottom_right"):
        return Qt.CursorShape.SizeFDiagCursor
    if mode in ("top_right", "bottom_left"):
        return Qt.CursorShape.SizeBDiagCursor
    if mode in ("left", "right"):
        return Qt.CursorShape.SizeHorCursor
    if mode in ("top", "bottom"):
        return Qt.CursorShape.SizeVerCursor
    return Qt.CursorShape.SizeAllCursor


class CanvasScene(QGraphicsScene):
    """Scene holding the image and bounding box items."""

    bbox_drawn = pyqtSignal(QRectF)
    bbox_selected_signal = pyqtSignal(int)
    bbox_double_clicked = pyqtSignal(int)
    bbox_moved_signal = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._pixmap_item: QGraphicsPixmapItem | None = None
        self._bbox_items: list[BBoxItem] = []
        self._drawing = False
        self._draw_mode = False
        self._draw_start: QPointF | None = None
        self._rubber_band: QGraphicsRectItem | None = None
        self._class_names: list[str] = ["object"]

        self._show_labels = True
        self._interaction_item: BBoxItem | None = None
        self._interaction_mode: str | None = None
        self._interaction_start_scene: QPointF | None = None
        self._interaction_start_rect: QRectF | None = None
        self._interaction_start_pos: QPointF | None = None

    @property
    def bbox_items(self) -> list[BBoxItem]:
        return self._bbox_items

    @property
    def is_interacting(self) -> bool:
        return self._drawing or self._interaction_item is not None

    def set_image(self, image_item: ImageItem, pixmap: QPixmap, class_names: list[str]) -> None:
        self._rubber_band = None
        self._drawing = False
        self._draw_start = None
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
            self.addItem(item)
            self._bbox_items.append(item)

    def set_show_labels(self, show: bool) -> None:
        self._show_labels = show
        for item in self._bbox_items:
            item.show_label = show
        self.update()

    def set_draw_mode(self, enabled: bool) -> None:
        self._draw_mode = enabled

    def set_editable(self, editable: bool) -> None:
        for item in self._bbox_items:
            item.set_editable(editable)

    def add_bbox_item(self, bbox: BoundingBox) -> BBoxItem:
        index = len(self._bbox_items)
        color = color_registry.get_color(bbox.class_index)
        class_name = self._class_names[bbox.class_index] if bbox.class_index < len(self._class_names) else str(bbox.class_index)
        item = BBoxItem(bbox, color, class_name, index)
        item.show_label = self._show_labels
        self.addItem(item)
        self._bbox_items.append(item)
        return item

    def remove_bbox_item(self, index: int) -> None:
        if 0 <= index < len(self._bbox_items):
            item = self._bbox_items.pop(index)
            self.removeItem(item)
            for i, it in enumerate(self._bbox_items):
                it.index = i

    def selected_bbox_index(self) -> int | None:
        for item in self._bbox_items:
            if item.isSelected():
                return item.index
        return None

    def select_bbox(self, index: int) -> None:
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
        self.clearSelection()
        self.bbox_selected_signal.emit(-1)

    # --- Interaction helpers ---

    def _selectable_items_at(self, scene_pos: QPointF) -> list[BBoxItem]:
        return [
            i for i in self.items(scene_pos)
            if isinstance(i, BBoxItem)
            and bool(i.flags() & QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable)
        ]

    def _find_best_item_and_mode(
        self, scene_pos: QPointF
    ) -> tuple[BBoxItem | None, str | None]:
        candidates = self._selectable_items_at(scene_pos)
        for item in candidates:
            mode = item._get_resize_mode(item.mapFromScene(scene_pos))
            if mode:
                return item, mode
        if candidates:
            return candidates[0], None
        return None, None

    def _update_interaction(self, scene_pos: QPointF) -> None:
        item = self._interaction_item
        diff = scene_pos - self._interaction_start_scene

        if self._interaction_mode is None:
            item.setPos(self._interaction_start_pos + diff)
        else:
            mode = self._interaction_mode
            rect = QRectF(self._interaction_start_rect)
            dx, dy = diff.x(), diff.y()

            if "left" in mode:
                rect.setLeft(rect.left() + dx)
            elif "right" in mode:
                rect.setRight(rect.right() + dx)
            if "top" in mode:
                rect.setTop(rect.top() + dy)
            elif "bottom" in mode:
                rect.setBottom(rect.bottom() + dy)

            if rect.width() < 5:
                if "left" in mode:
                    rect.setLeft(rect.right() - 5)
                else:
                    rect.setRight(rect.left() + 5)
            if rect.height() < 5:
                if "top" in mode:
                    rect.setTop(rect.bottom() - 5)
                else:
                    rect.setBottom(rect.top() + 5)

            item.setRect(rect)

    def _update_hover_cursor(self, scene_pos: QPointF) -> None:
        views = self.views()
        if not views:
            return
        viewport = views[0].viewport()
        candidates = self._selectable_items_at(scene_pos)
        for item in candidates:
            mode = item._get_resize_mode(item.mapFromScene(scene_pos))
            if mode:
                viewport.setCursor(_cursor_for_resize_mode(mode))
                return
        if candidates:
            viewport.setCursor(Qt.CursorShape.SizeAllCursor)
        else:
            viewport.unsetCursor()

    # --- Mouse events ---

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._draw_mode and event.button() == Qt.MouseButton.LeftButton:
            self._drawing = True
            self._draw_start = event.scenePos()
            self._rubber_band = QGraphicsRectItem()
            self._rubber_band.setPen(QPen(QColor(255, 255, 0), 2, Qt.PenStyle.DashLine))
            self._rubber_band.setBrush(QBrush(QColor(255, 255, 0, 30)))
            self.addItem(self._rubber_band)
            return

        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        item, mode = self._find_best_item_and_mode(event.scenePos())
        if item is not None:
            self.clearSelection()
            item.setSelected(True)
            self._interaction_item = item
            self._interaction_mode = mode
            self._interaction_start_scene = event.scenePos()
            if mode is None:
                self._interaction_start_pos = item.pos()
            else:
                self._interaction_start_rect = QRectF(item.rect())
            self.bbox_selected_signal.emit(item.index)
            event.accept()
        else:
            self.clearSelection()
            self.bbox_selected_signal.emit(-1)
            event.ignore()

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._drawing and self._draw_start and self._rubber_band:
            if sip.isdeleted(self._rubber_band):
                self._rubber_band = None
                self._drawing = False
                self._draw_start = None
                return
            rect = QRectF(self._draw_start, event.scenePos()).normalized()
            self._rubber_band.setRect(rect)
            return

        if self._interaction_item is not None:
            self._update_interaction(event.scenePos())
        elif not self._draw_mode and not (event.buttons() & Qt.MouseButton.LeftButton):
            self._update_hover_cursor(event.scenePos())

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        if self._drawing and self._rubber_band:
            rect = self._rubber_band.rect()
            self.removeItem(self._rubber_band)
            self._rubber_band = None
            self._drawing = False
            self._draw_start = None
            if rect.width() > 5 and rect.height() > 5:
                self.bbox_drawn.emit(rect)
            return

        if self._interaction_item is not None and event.button() == Qt.MouseButton.LeftButton:
            item = self._interaction_item
            item.sync_bbox_from_pos()
            self._interaction_item = None
            self._interaction_mode = None
            self._interaction_start_scene = None
            self._interaction_start_rect = None
            self._interaction_start_pos = None
            item.setSelected(True)
            self.bbox_moved_signal.emit()
            return

        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        item = self.itemAt(event.scenePos(), self.views()[0].transform())
        if isinstance(item, BBoxItem):
            self.bbox_double_clicked.emit(item.index)
            return
        super().mouseDoubleClickEvent(event)
