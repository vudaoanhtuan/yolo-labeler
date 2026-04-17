from dataclasses import dataclass, field
from pathlib import Path

from yolo_labeler.models.bbox import BoundingBox


@dataclass
class ImageItem:
    image_path: Path
    label_path: Path
    bboxes: list[BoundingBox] = field(default_factory=list)
    labels_loaded: bool = field(default=False, repr=False)
    modified: bool = field(default=False, repr=False)

    @property
    def name(self) -> str:
        return self.image_path.stem
