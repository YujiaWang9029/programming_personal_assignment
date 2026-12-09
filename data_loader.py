import csv
from datetime import datetime
from pathlib import Path


REQUIRED_COLUMNS = ("Member_number", "Date", "itemDescription")
DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "Supermarket_dataset_PAI.csv"


def normalize_item_name(value):
    return " ".join((value or "").split()).casefold()


def load_baskets(path):
    """Group cleaned item records by member and date, preserving repeated items."""
    baskets = {}

    with Path(path).open(encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        columns = reader.fieldnames or []
        missing_columns = [column for column in REQUIRED_COLUMNS if column not in columns]
        if missing_columns:
            raise ValueError(f"Missing CSV columns: {', '.join(missing_columns)}")

        for record in reader:
            member = (record["Member_number"] or "").strip()
            raw_date = (record["Date"] or "").strip()
            item = normalize_item_name(record["itemDescription"])
            if not member or not raw_date or not item:
                raise ValueError(f"CSV line {reader.line_num}: missing member, date or item")

            try:
                clean_date = datetime.strptime(raw_date, "%d-%m-%Y").date().isoformat()
            except ValueError as error:
                raise ValueError(f"CSV line {reader.line_num}: invalid date {raw_date!r}") from error

            basket_key = (member, clean_date)
            if basket_key not in baskets:
                baskets[basket_key] = []

            baskets[basket_key].append(item)

    return baskets


if __name__ == "__main__":
    baskets = load_baskets(DEFAULT_CSV)
    print(f"Baskets: {len(baskets)}")
    print(baskets[("1808", "2015-07-21")])
    item_sum=0
    for items in baskets.values():
        item_sum+=len(items)-len(set(items))
    print(item_sum)
