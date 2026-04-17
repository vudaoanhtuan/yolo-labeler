from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import (
    QGraphicsRectItem,
    QStyleOptionGraphicsItem,
    QWidget,
)

from yolo_labeler.models.bbox import BoundingBox

_GRAB_MARGIN = 6.0


class BBoxItem(QGraphicsRectItem):
    """Visual representation of a single bounding box on the canvas."""

    def __init__(
        self,
        bbox: BoundingBox,
        color: QColor,
        class_name: str,
        index: int,
    ) -> None:
        super().__init__(
            QRectF(bbox.x_min, bbox.y_min, bbox.width, bbox.height)
        )
        self.bbox = bbox
        self.color = color
        self.class_name = class_name
        self.index = index
        self.show_label = True

        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable, False)
        self.setAcceptHoverEvents(False)
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)

        fill = QColor(color)
        fill.setAlpha(38)
        self.setBrush(QBrush(fill))
        self.setPen(QPen(color, 2))

    def set_editable(self, editable: bool) -> None:
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable, editable)

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        fillColor = QColor(self.color)
        if self.isSelected():
            fillColor.setAlpha(38)
            pen = QPen(self.color, 3, Qt.PenStyle.DashLine)
        else:
            fillColor.setAlpha(12)
            pen = QPen(self.color, 2)

        painter.setBrush(QBrush(fillColor))
        painter.setPen(pen)
        painter.drawRect(self.rect())

        if not self.show_label:
            return

        label = self.class_name
        font = QFont("Sans", 10)
        font.setBold(True)
        painter.setFont(font)

        metrics = painter.fontMetrics()
        text_width = metrics.horizontalAdvance(label) + 6
        text_height = metrics.height() + 2

        label_rect = QRectF(
            self.rect().x(),
            self.rect().y() - text_height,
            text_width,
            text_height,
        )

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(self.color))
        painter.drawRect(label_rect)

        painter.setPen(QPen(QColor(255, 255, 255)))
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, label)

    def sync_bbox_from_pos(self) -> None:
        """Update the BoundingBox model from the current item position."""
        rect = self.rect()
        pos = self.pos()
        self.bbox.x_min = int(rect.x() + pos.x())
        self.bbox.y_min = int(rect.y() + pos.y())
        self.bbox.x_max = self.bbox.x_min + int(rect.width())
        self.bbox.y_max = self.bbox.y_min + int(rect.height())

    def _get_resize_mode(self, pos: QPointF) -> str | None:
        rect = self.rect()
        x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
        px, py = pos.x(), pos.y()

        left = px <= x + _GRAB_MARGIN
        right = px >= x + w - _GRAB_MARGIN
        top = py <= y + _GRAB_MARGIN
        bottom = py >= y + h - _GRAB_MARGIN

        if top and left:
            return "top_left"
        if top and right:
            return "top_right"
        if bottom and left:
            return "bottom_left"
        if bottom and right:
            return "bottom_right"
        if top:
            return "top"
        if bottom:
            return "bottom"
        if left:
            return "left"
        if right:
            return "right"
        return None
