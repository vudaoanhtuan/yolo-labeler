from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from yolo_labeler.controllers.annotation_controller import AnnotationController
from yolo_labeler.controllers.navigation_controller import NavigationController
from yolo_labeler.models.dataset import Dataset
from yolo_labeler.models.image_item import ImageItem
from yolo_labeler.views.canvas.canvas_scene import CanvasScene
from yolo_labeler.views.canvas.canvas_view import CanvasView
from yolo_labeler.views.panels.image_list import ImageListPanel
from yolo_labeler.views.panels.object_list import ObjectListPanel
from yolo_labeler.views.panels.toolbar import ToolBar


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()

        # --- Components ---
        self._toolbar = ToolBar()
        self._scene = CanvasScene()
        self._canvas_view = CanvasView(self._scene)
        self._image_list = ImageListPanel()
        self._object_list = ObjectListPanel()

        # --- Controllers ---
        self._nav = NavigationController()
        self._annotation = AnnotationController(self._scene)

        # --- Layout ---
        self.addToolBar(self._toolbar)

        # Right panel: image list (top) + object list (bottom)
        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.addWidget(self._image_list)
        right_splitter.addWidget(self._object_list)
        right_splitter.setStretchFactor(0, 1)
        right_splitter.setStretchFactor(1, 1)
        right_splitter.setMinimumWidth(220)
        right_splitter.setMaximumWidth(320)

        # Main splitter: canvas (left) | right panel
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.addWidget(self._canvas_view)
        main_splitter.addWidget(right_splitter)
        main_splitter.setStretchFactor(0, 1)
        main_splitter.setStretchFactor(1, 0)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(main_splitter)

        # Status bar — path label on the left, fixed-width labels on the right
        self._status_path = QLabel("")
        self._status_path.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.statusBar().addWidget(self._status_path)

        self._status_mode = QLabel("Edit Mode")
        self._status_mode.setFixedWidth(80)
        self._status_coords = QLabel("(—, —)")
        self._status_coords.setFixedWidth(110)
        self._status_counter = QLabel("")
        self._status_counter.setFixedWidth(80)
        for lbl in (self._status_mode, self._status_coords, self._status_counter):
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.statusBar().addPermanentWidget(lbl)

        # --- Wire everything ---
        self._wire_signals()
        self._setup_shortcuts()

        # Sync initial mode
        self._on_mode_changed(self._toolbar.current_mode())

    def _wire_signals(self) -> None:
        # Toolbar → actions
        self._toolbar.open_requested.connect(self._on_open)
        self._toolbar.reload_requested.connect(self._on_reload)
        self._toolbar.mode_changed.connect(self._on_mode_changed)
        self._toolbar.show_labels_changed.connect(self._scene.set_show_labels)
        self._toolbar.zoom_in_requested.connect(self._canvas_view.zoom_in)
        self._toolbar.zoom_out_requested.connect(self._canvas_view.zoom_out)
        self._toolbar.fit_requested.connect(self._canvas_view.fit_to_scene)
        self._toolbar.prev_image.connect(self._go_prev)
        self._toolbar.next_image.connect(self._go_next)

        # Navigation → UI
        self._nav.dataset_loaded.connect(self._on_dataset_loaded)
        self._nav.image_changed.connect(self._on_image_changed)

        # Image list → navigation
        self._image_list.image_selected.connect(self._go_to)

        # Annotation → UI
        self._annotation.bboxes_updated.connect(self._refresh_object_list)
        self._annotation.draw_mode_changed.connect(self._canvas_view.set_draw_mode)
        self._annotation.labels_saved.connect(self._image_list.refresh_indicators)

        # Canvas selection ↔ object list
        self._scene.bbox_selected_signal.connect(self._object_list.select_object)
        self._object_list.object_selected.connect(self._scene.select_bbox)

        # Object list actions
        self._object_list.add_requested.connect(self._annotation.enter_draw_mode)
        self._object_list.delete_requested.connect(self._on_delete_bbox)
        self._object_list.change_class_requested.connect(self._annotation.change_class)

        # Mouse position → status bar
        self._canvas_view.mouse_scene_pos.connect(self._on_mouse_scene_pos)

    def _setup_shortcuts(self) -> None:
        QShortcut(QKeySequence.StandardKey.Open, self).activated.connect(self._on_open)
        QShortcut(QKeySequence(Qt.Key.Key_M), self).activated.connect(
            self._toolbar._mode_btn.toggle
        )

        # Zoom
        for seq in (QKeySequence.StandardKey.ZoomIn, QKeySequence("Ctrl+="), QKeySequence("Ctrl++")):
            QShortcut(seq, self).activated.connect(self._canvas_view.zoom_in)
        for seq in (QKeySequence.StandardKey.ZoomOut, QKeySequence("Ctrl+-"), QKeySequence("Ctrl+_")):
            QShortcut(seq, self).activated.connect(self._canvas_view.zoom_out)
        QShortcut(QKeySequence("Ctrl+0"), self).activated.connect(self._canvas_view.fit_to_scene)

        # Image navigation
        QShortcut(QKeySequence(Qt.Key.Key_A), self).activated.connect(self._go_prev)
        QShortcut(QKeySequence(Qt.Key.Key_D), self).activated.connect(self._go_next)

        # Bbox selection cycling
        QShortcut(QKeySequence(Qt.Key.Key_BracketLeft), self).activated.connect(self._annotation.select_prev)
        QShortcut(QKeySequence(Qt.Key.Key_BracketRight), self).activated.connect(self._annotation.select_next)

        # Bbox nudge (arrow keys)
        QShortcut(QKeySequence(Qt.Key.Key_Left), self).activated.connect(lambda: self._annotation.move_selected(-1, 0))
        QShortcut(QKeySequence(Qt.Key.Key_Right), self).activated.connect(lambda: self._annotation.move_selected(1, 0))
        QShortcut(QKeySequence(Qt.Key.Key_Up), self).activated.connect(lambda: self._annotation.move_selected(0, -1))
        QShortcut(QKeySequence(Qt.Key.Key_Down), self).activated.connect(lambda: self._annotation.move_selected(0, 1))

        # Annotation
        QShortcut(QKeySequence(Qt.Key.Key_W), self).activated.connect(self._annotation.enter_draw_mode)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self).activated.connect(self._annotation.exit_draw_mode)
        for key in (Qt.Key.Key_X, Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            QShortcut(QKeySequence(key), self).activated.connect(self._annotation.delete_selected)

        # Reload
        QShortcut(QKeySequence("Ctrl+R"), self).activated.connect(self._on_reload)

    # --- Navigation (guarded) ---

    def _go_prev(self) -> None:
        if not self._scene.is_interacting:
            self._nav.go_prev()

    def _go_next(self) -> None:
        if not self._scene.is_interacting:
            self._nav.go_next()

    def _go_to(self, index: int) -> None:
        if not self._scene.is_interacting:
            self._nav.go_to(index)

    # --- Slots ---

    def _on_open(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Open Dataset Directory")
        if path:
            from pathlib import Path
            self._nav.open_dataset(Path(path))

    def _on_reload(self) -> None:
        self._nav.reload()
        self._image_list.refresh_indicators()

    def _on_dataset_loaded(self, dataset: Dataset) -> None:
        self._annotation.set_dataset(dataset)
        self._image_list.set_dataset(dataset)
        self.setWindowTitle(f"YOLO Labeler — {dataset.root_dir.name}")
        self._status_path.setText(str(dataset.root_dir))

    def _on_image_changed(self, img: ImageItem, pixmap: QPixmap) -> None:
        # Notify annotation controller so it stores image dimensions
        self._annotation.set_image(img, pixmap.width(), pixmap.height())

        # Render the scene
        class_names = self._nav.dataset.class_names if self._nav.dataset else ["object"]
        self._scene.set_image(img, pixmap, class_names)

        # Apply current mode
        is_edit = self._toolbar.current_mode() == "edit"
        self._scene.set_editable(is_edit)
        self._object_list.set_editing_enabled(is_edit)

        # Update panels
        self._object_list.set_bboxes(img.bboxes, class_names)
        self._image_list.select_image(self._nav.image_index)

        self._canvas_view.fit_to_scene()
        total = len(self._nav.dataset.images) if self._nav.dataset else 0
        self._status_counter.setText(f"{self._nav.image_index + 1} / {total}")

        self._update_status_mode()

    def _on_mode_changed(self, mode: str) -> None:
        is_edit = mode == "edit"
        self._annotation.set_annotation_mode(is_edit)
        self._object_list.set_editing_enabled(is_edit)
        self._canvas_view.set_draw_mode(False)
        self._update_status_mode()

    def _on_mouse_scene_pos(self, scene_pos: QPointF) -> None:
        """Update the X, Y coordinate readout in the status bar."""
        w = self._annotation._img_width
        h = self._annotation._img_height
        if w > 0 and h > 0:
            x = max(0, min(w - 1, int(scene_pos.x())))
            y = max(0, min(h - 1, int(scene_pos.y())))
            self._status_coords.setText(f"({x}, {y})")
        else:
            self._status_coords.setText("(—, —)")

    def _on_delete_bbox(self, index: int) -> None:
        self._scene.select_bbox(index)
        self._annotation.delete_selected()

    def _refresh_object_list(self) -> None:
        img = self._nav.current_image()
        if img and self._nav.dataset:
            self._object_list.set_bboxes(img.bboxes, self._nav.dataset.class_names)

    def _update_status_mode(self) -> None:
        mode = "Edit" if self._toolbar.current_mode() == "edit" else "View"
        self._status_mode.setText(f"{mode} Mode")
        self._status_coords.setText("(—, —)")
