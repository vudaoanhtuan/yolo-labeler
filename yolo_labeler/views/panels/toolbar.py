from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QLabel,
    QPushButton,
    QSizePolicy,
    QToolBar,
)


class ToolBar(QToolBar):
    """Top toolbar: open, mode toggle, zoom, fit, image navigation."""

    open_requested = pyqtSignal()
    reload_requested = pyqtSignal()
    mode_changed = pyqtSignal(str)       # "edit" or "view"
    zoom_in_requested = pyqtSignal()
    zoom_out_requested = pyqtSignal()
    fit_requested = pyqtSignal()
    prev_image = pyqtSignal()
    next_image = pyqtSignal()

    def __init__(self) -> None:
        super().__init__("Main Toolbar")
        self.setMovable(False)

        # Open Dataset
        self._open_btn = QPushButton("Open Dataset")
        self._open_btn.setToolTip("Open dataset directory (Ctrl+O)")
        self._open_btn.clicked.connect(self.open_requested)
        self.addWidget(self._open_btn)

        self._reload_btn = QPushButton("Reload")
        self._reload_btn.setToolTip("Reload label data from disk")
        self._reload_btn.clicked.connect(self.reload_requested)
        self.addWidget(self._reload_btn)

        self.addSeparator()

        # Mode toggle
        self._mode_btn = QPushButton("Edit Mode")
        self._mode_btn.setToolTip("Toggle View/Edit Mode (M)")
        self._mode_btn.setCheckable(True)
        self._mode_btn.setChecked(True)
        self._mode_btn.toggled.connect(self._on_mode_toggled)
        self.addWidget(self._mode_btn)

        self.addSeparator()

        # Zoom controls
        self._zoom_in_btn = QPushButton("Zoom In")
        self._zoom_in_btn.setToolTip("Zoom In (Ctrl++)")
        self._zoom_in_btn.clicked.connect(self.zoom_in_requested)
        self.addWidget(self._zoom_in_btn)

        self._zoom_out_btn = QPushButton("Zoom Out")
        self._zoom_out_btn.setToolTip("Zoom Out (Ctrl+-)")
        self._zoom_out_btn.clicked.connect(self.zoom_out_requested)
        self.addWidget(self._zoom_out_btn)

        self._fit_btn = QPushButton("Fit")
        self._fit_btn.setToolTip("Fit image to window")
        self._fit_btn.clicked.connect(self.fit_requested)
        self.addWidget(self._fit_btn)

        self.addSeparator()

        # Image navigation
        self._prev_btn = QPushButton("<")
        self._prev_btn.setFixedWidth(30)
        self._prev_btn.setToolTip("Previous image (Left arrow)")
        self._prev_btn.clicked.connect(self.prev_image)
        self.addWidget(self._prev_btn)

        self._image_label = QLabel("  No image  ")
        self.addWidget(self._image_label)

        self._next_btn = QPushButton(">")
        self._next_btn.setFixedWidth(30)
        self._next_btn.setToolTip("Next image (Right arrow)")
        self._next_btn.clicked.connect(self.next_image)
        self.addWidget(self._next_btn)

        # Right spacer
        spacer = QLabel()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.addWidget(spacer)

    def set_image_label(self, text: str) -> None:
        self._image_label.setText(f"  {text}  ")

    def current_mode(self) -> str:
        return "edit" if self._mode_btn.isChecked() else "view"

    def _on_mode_toggled(self, checked: bool) -> None:
        self._mode_btn.setText("Edit Mode" if checked else "View Mode")
        self.mode_changed.emit("edit" if checked else "view")
