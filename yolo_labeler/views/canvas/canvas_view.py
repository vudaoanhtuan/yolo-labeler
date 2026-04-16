from PyQt6.QtCore import QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QGraphicsView

from yolo_labeler.views.canvas.canvas_scene import CanvasScene

_ZOOM_FACTOR = 1.15
_MIN_ZOOM = 0.1
_MAX_ZOOM = 20.0


class CanvasView(QGraphicsView):
    """Graphics view with zoom, pan, and mouse position tracking."""

    mouse_scene_pos = pyqtSignal(QPointF)

    def __init__(self, scene: CanvasScene) -> None:
        super().__init__(scene)
        self._zoom_level = 1.0

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.FullViewportUpdate
        )
        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def fit_to_scene(self) -> None:
        """Fit the scene content to the viewport, maximizing image size."""
        scene = self.scene()
        if scene and not scene.sceneRect().isEmpty():
            self.resetTransform()
            self._zoom_level = 1.0
            self.fitInView(scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
            self._zoom_level = self.transform().m11()

    def zoom_by(self, factor: float) -> None:
        """Apply zoom by a given factor, respecting min/max constraints."""
        new_zoom = self._zoom_level * factor
        if _MIN_ZOOM <= new_zoom <= _MAX_ZOOM:
            self._zoom_level = new_zoom
            self.scale(factor, factor)

    def zoom_in(self) -> None:
        self.zoom_by(_ZOOM_FACTOR)

    def zoom_out(self) -> None:
        self.zoom_by(1.0 / _ZOOM_FACTOR)

    def wheelEvent(self, event) -> None:  # type: ignore[override]
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            angle = event.angleDelta().y()
            if angle > 0:
                self.zoom_in()
            elif angle < 0:
                self.zoom_out()
        else:
            super().wheelEvent(event)

    def set_draw_mode(self, enabled: bool) -> None:
        """Switch between draw mode (crosshair) and pan mode (hand)."""
        if enabled:
            self.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            self.unsetCursor()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        scene_pos = self.mapToScene(event.pos())
        self.mouse_scene_pos.emit(scene_pos)
        super().mouseMoveEvent(event)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        """Re-fit image when the view is resized."""
        super().resizeEvent(event)
        self.fit_to_scene()
