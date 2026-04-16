from dataclasses import dataclass, field
from pathlib import Path

from yolo_labeler.models.image_item import ImageItem


@dataclass
class Dataset:
    root_dir: Path
    images: list[ImageItem] = field(default_factory=list)
    classes: list[str] = field(default_factory=list)

    @property
    def is_single_class(self) -> bool:
        return len(self.classes) <= 1

    @property
    def class_names(self) -> list[str]:
        """Always returns at least ['object']."""
        return self.classes if self.classes else ["object"]
