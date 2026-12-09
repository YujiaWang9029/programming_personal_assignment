import argparse
import sqlite3
import webbrowser
from contextlib import closing
from datetime import date
from pathlib import Path

from basket_analytics import BasketAnalytics
from basket_database import (
    DEFAULT_DB,
    connect_database,
    database_has_data,
    import_baskets,
    initialize_database,
)
from basket_export import export_item_lines
from basket_repository import BasketRepository
from data_loader import DEFAULT_CSV, load_baskets
from item_recommendations import build_cooccurrence_graph, most_common_pairs, recommend_items


DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"


def read_date(prompt, *, optional=False):
    value = input(prompt).strip()
    if optional and not value:
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("Enter a valid date in YYYY-MM-DD format.") from error
    if parsed.isoformat() != value:
        raise ValueError("Enter a valid date in YYYY-MM-DD format.")
    return value


def print_rows(headers, rows, *, limit=None):
    if not rows:
        print("No results.")
        return
    print(*headers, sep=" | ")
    for row in rows[:limit]:
        print(*row, sep=" | ")
    if limit is not None and len(rows) > limit:
        print(f"Showing {limit:,} of {len(rows):,} results. Use filters to narrow the results.")


class BasketMenu:
    def __init__(self, database, output_dir):
        self.database = database
        self.output_dir = output_dir
        self.repository = BasketRepository(database)
        self.analytics = BasketAnalytics(database)

    def run(self):
        actions = {
            "1": ("Import or refresh dataset", self.import_dataset),
            "2": ("View or filter cleaned records", self.view_records),
            "3": ("Add a basket item", self.add_item),
            "4": ("Update an item quantity", self.update_item),
            "5": ("Delete a basket item", self.delete_item),
            "6": ("Show summary reports", self.show_summary),
            "7": ("Show purchases by member", self.show_member_purchases),
            "8": ("Recommend related items", self.recommend),
            "9": ("Show common item pairs", self.show_common_pairs),
            "10": ("Generate and view charts", self.show_charts),
            "11": ("Export filtered records to CSV", self.export_filtered_records),
            "12": ("Export all cleaned records to CSV", self.export_all_records),
        }
        while True:
            print("\nSupermarket Basket Analytics")
            for key, (label, _) in actions.items():
                print(f"{key}. {label}")
            print("0. Exit")
            try:
                choice = input("Choose an option: ").strip()
                if choice == "0":
                    return
                if choice not in actions:
                    print("Unknown option. Enter a number from the menu.")
                    continue
                actions[choice][1]()
            except (EOFError, KeyboardInterrupt):
                return
            except (ValueError, OSError, sqlite3.Error) as error:
                print(f"Could not complete the action: {error}")

    def import_dataset(self):
        csv_path = input("CSV path [Enter for supplied dataset]: ").strip()
        baskets = load_baskets(Path(csv_path) if csv_path else DEFAULT_CSV)
        if not baskets:
            raise ValueError("The CSV contains no basket records.")

        replace = database_has_data(self.database)
        if replace:
            print("Refreshing replaces the current database data and any manual edits.")
            if input("Type REFRESH to confirm, or press Enter to cancel: ").strip() != "REFRESH":
                print("Refresh cancelled.")
                return

        import_baskets(self.database, baskets, replace=replace)
        print(f"Imported {len(baskets):,} baskets.")

    @staticmethod
    def read_filters():
        print("Leave any filter blank to skip it.")
        member = input("Member number: ").strip() or None
        item = input("Item name: ").strip() or None
        start_date = read_date("From date [YYYY-MM-DD]: ", optional=True)
        end_date = read_date("To date [YYYY-MM-DD]: ", optional=True)
        if start_date and end_date and start_date > end_date:
            raise ValueError("The start date must be on or before the end date.")
        return {"member_number": member, "item_name": item, "start_date": start_date, "end_date": end_date}

    def view_records(self):
        rows = self.repository.find_item_lines(**self.read_filters())
        print_rows(("Member", "Date", "Item", "Quantity"), rows, limit=20)

    @staticmethod
    def read_item_location():
        member = input("Member number: ").strip()
        basket_date = read_date("Basket date [YYYY-MM-DD]: ")
        item = input("Item name: ").strip()
        return member, basket_date, item

    def add_item(self):
        location = self.read_item_location()
        quantity = int(input("Quantity to add: "))
        self.repository.add_item(*location, quantity)
        print("Item added.")

    def update_item(self):
        location = self.read_item_location()
        quantity = int(input("New quantity: "))
        updated = self.repository.set_item_quantity(*location, quantity)
        print("Quantity updated." if updated else "No matching item was found in that basket.")

    def delete_item(self):
        deleted = self.repository.delete_item(*self.read_item_location())
        print("Item deleted." if deleted else "No matching item was found in that basket.")

    def show_summary(self):
        print("\nTotals")
        print_rows(("Metric", "Count"), tuple(self.analytics.summary().items()))
        print("\nMost purchased items")
        print_rows(("Item", "Units purchased"), self.analytics.item_frequency())
        print("\nLeast purchased items")
        print_rows(("Item", "Units purchased"), self.analytics.item_frequency(least=True))
        print("\nMost active members")
        print_rows(("Member", "Baskets"), self.analytics.most_active_members())
        print("\nMonthly basket activity")
        print_rows(("Month", "Baskets"), self.analytics.monthly_activity())
        print("\nBasket size distribution")
        print_rows(("Item units per basket", "Baskets"), self.analytics.basket_size_distribution())

    def show_member_purchases(self):
        member = input("Member number [Enter to preview all]: ").strip() or None
        rows = self.analytics.member_purchase_counts(member)
        print_rows(("Member", "Baskets", "Units purchased"), rows, limit=20)

    def recommend(self):
        item = input("Item name: ").strip()
        if not item:
            raise ValueError("Enter an item name.")
        graph = build_cooccurrence_graph(self.repository.iter_basket_items())
        print_rows(("Related item", "Shared baskets"), recommend_items(graph, item))

    def show_common_pairs(self):
        graph = build_cooccurrence_graph(self.repository.iter_basket_items())
        print_rows(("Item one", "Item two", "Shared baskets"), most_common_pairs(graph))

    def show_charts(self):
        try:
            from basket_charts import generate_charts
        except ModuleNotFoundError as error:
            raise ValueError("Install chart dependencies with python -m pip install -r requirements.txt.") from error

        paths = generate_charts(self.analytics, self.output_dir / "charts")
        print("Saved charts:")
        for path in paths:
            print(path.resolve())
        if input("Open the charts now? [y/N]: ").strip().lower() == "y":
            for path in paths:
                webbrowser.open(path.resolve().as_uri())

    def export_filtered_records(self):
        rows = self.repository.find_item_lines(**self.read_filters())
        self.save_records("filtered_basket_items.csv", rows)

    def export_all_records(self):
        self.save_records("cleaned_basket_items.csv", self.repository.find_item_lines())

    def save_records(self, filename, rows):
        if not rows:
            print("No records matched. No CSV was written.")
            return
        path = self.output_dir / filename
        if path.exists() and input(f"Replace {path.name}? [y/N]: ").strip().lower() != "y":
            print("Export cancelled.")
            return
        export_item_lines(path, rows)
        print(f"Exported {len(rows):,} item lines to {path.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="Manage and analyse supermarket basket data.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite database path.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Folder for charts and CSV files.")
    args = parser.parse_args()
    try:
        with closing(connect_database(args.db)) as database:
            initialize_database(database)
            print(f"Database: {args.db}")
            BasketMenu(database, args.output_dir).run()
    except (OSError, sqlite3.Error) as error:
        parser.exit(1, f"Could not open the database: {error}\n")


if __name__ == "__main__":
    main()
