from pathlib import Path

from yolo_labeler.models.bbox import BoundingBox


def read_yolo_labels(path: Path, img_width: int, img_height: int) -> list[BoundingBox]:
    """Read YOLO-format labels from a .txt file, converting to absolute pixel coords.

    Each line: class_index x_center y_center width height (space-separated, normalized 0-1).
    Returns [] if file does not exist or is empty.
    """
    if not path.exists():
        return []

    bboxes: list[BoundingBox] = []
    for line in path.read_text().strip().splitlines():
        parts = line.strip().split()
        if len(parts) != 5:
            continue
        class_index = int(parts[0])
        x_center, y_center, w, h = (float(p) for p in parts[1:])

        x_min = int((x_center - w / 2) * img_width)
        y_min = int((y_center - h / 2) * img_height)
        x_max = int((x_center + w / 2) * img_width)
        y_max = int((y_center + h / 2) * img_height)

        bboxes.append(BoundingBox(class_index, x_min, y_min, x_max, y_max))
    return bboxes


def write_yolo_labels(path: Path, bboxes: list[BoundingBox], img_width: int, img_height: int) -> None:
    """Write YOLO-format labels to a .txt file, converting from absolute pixel coords.

    Creates the parent directory if it does not exist.
    Writes an empty file when bboxes is empty (preserves the labeled indicator).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for b in bboxes:
        x_center = (b.x_min + b.x_max) / 2.0 / img_width
        y_center = (b.y_min + b.y_max) / 2.0 / img_height
        width = b.width / img_width
        height = b.height / img_height
        lines.append(f"{b.class_index} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}")
    path.write_text("\n".join(lines) + ("\n" if lines else ""))
