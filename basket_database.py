import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

from data_loader import DEFAULT_CSV, load_baskets


DEFAULT_DB = DEFAULT_CSV.with_name("supermarket.sqlite3")
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect_database(path=DEFAULT_DB):
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(connection):
    connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def database_has_data(connection):
    return bool(connection.execute("""
        SELECT EXISTS(SELECT 1 FROM members)
            OR EXISTS(SELECT 1 FROM items)
            OR EXISTS(SELECT 1 FROM baskets)
    """).fetchone()[0])


def import_initial_baskets(connection, baskets):
    import_baskets(connection, baskets)


def import_baskets(connection, baskets, *, replace=False):
    initialize_database(connection)
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        if database_has_data(connection):
            if not replace:
                raise ValueError("The database already contains basket data.")
            connection.execute("DELETE FROM basket_items")
            connection.execute("DELETE FROM baskets")
            connection.execute("DELETE FROM items")
            connection.execute("DELETE FROM members")

        members = sorted({member for member, _ in baskets})
        item_names = sorted({item for items in baskets.values() for item in items})
        connection.executemany(
            "INSERT OR IGNORE INTO members (member_number) VALUES (?)",
            ((member,) for member in members),
        )
        connection.executemany(
            "INSERT OR IGNORE INTO items (item_name) VALUES (?)",
            ((item,) for item in item_names),
        )
        connection.executemany(
            "INSERT INTO baskets (member_number, basket_date) VALUES (?, ?)",
            baskets,
        )

        item_ids = {
            name: item_id
            for item_id, name in connection.execute("SELECT item_id, item_name FROM items")
        }
        basket_ids = {
            (member, date): basket_id
            for basket_id, member, date in connection.execute(
                "SELECT basket_id, member_number, basket_date FROM baskets"
            )
        }
        connection.executemany(
            "INSERT INTO basket_items (basket_id, item_id, quantity) VALUES (?, ?, ?)",
            (
                (basket_ids[key], item_ids[item], quantity)
                for key, items in baskets.items()
                for item, quantity in Counter(items).items()
            ),
        )


if __name__ == "__main__":
    baskets = load_baskets(DEFAULT_CSV)
    with closing(connect_database()) as database:
        try:
            import_initial_baskets(database, baskets)
        except ValueError as error:
            raise SystemExit(str(error)) from error
    print(f"Imported {len(baskets):,} baskets into {DEFAULT_DB}")
