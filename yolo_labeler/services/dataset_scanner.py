from pathlib import Path

from yolo_labeler.models.dataset import Dataset
from yolo_labeler.models.image_item import ImageItem

_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def scan_dataset(root: Path) -> Dataset:
    """Scan a YOLO dataset root directory.

    Expected structure:
        root/
            images/       <- source images
            labels/       <- YOLO .txt files (created on first save)
            .classes.txt  <- optional class list (one name per line)

    Returns a Dataset with all images found. Labels are lazy-loaded later.
    """
    dataset = Dataset(root_dir=root)

    # Load class names
    classes_file = root / ".classes.txt"
    if classes_file.exists():
        lines = [ln.strip() for ln in classes_file.read_text().splitlines()]
        dataset.classes = [ln for ln in lines if ln]

    # Enumerate images
    images_dir = root / "images"
    labels_dir = root / "labels"

    if not images_dir.is_dir():
        return dataset

    for img_path in sorted(images_dir.iterdir()):
        if img_path.suffix.lower() not in _IMAGE_EXTS:
            continue
        label_path = labels_dir / f"{img_path.stem}.txt"
        dataset.images.append(ImageItem(image_path=img_path, label_path=label_path))

    return dataset
