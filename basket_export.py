import csv
from pathlib import Path
from tempfile import NamedTemporaryFile


def export_item_lines(path, rows):
    """Write a cleaned basket-item export with one row per basket and item."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8-sig", newline="", dir=path.parent, delete=False
        ) as file:
            temporary = Path(file.name)
            writer = csv.writer(file)
            writer.writerow(("member_number", "basket_date", "item_name", "quantity"))
            writer.writerows(rows)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
