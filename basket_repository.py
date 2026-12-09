from datetime import date
from itertools import groupby
from operator import itemgetter

from data_loader import normalize_item_name


class BasketRepository:
    def __init__(self, database):
        self.database = database

    def get_basket_items(self, member_number, basket_date):
        sql = """
            SELECT i.item_name, bi.quantity
            FROM baskets AS b
            JOIN basket_items AS bi ON bi.basket_id = b.basket_id
            JOIN items AS i ON i.item_id = bi.item_id
            WHERE b.member_number = ? AND b.basket_date = ?
            ORDER BY i.item_name
        """
        return self.database.execute(sql, (member_number, basket_date)).fetchall()

    def iter_basket_items(self):
        """Yield the item names in each non-empty basket for co-occurrence analysis."""
        rows = self.database.execute("""
            SELECT bi.basket_id, i.item_name
            FROM basket_items AS bi
            JOIN items AS i ON i.item_id = bi.item_id
            ORDER BY bi.basket_id, bi.item_id
        """)
        for _, basket_rows in groupby(rows, key=itemgetter(0)):
            yield tuple(item_name for _, item_name in basket_rows)

    def find_item_lines(self, *, member_number=None, item_name=None, start_date=None, end_date=None):
        """Return matching member, date, item and quantity rows."""
        conditions = []
        parameters = []
        for condition, value in (
            ("b.member_number = ?", member_number),
            ("i.item_name = ?", normalize_item_name(item_name) if item_name is not None else None),
            ("b.basket_date >= ?", start_date),
            ("b.basket_date <= ?", end_date),
        ):
            if value is not None:
                conditions.append(condition)
                parameters.append(value)

        sql = """
            SELECT b.member_number, b.basket_date, i.item_name, bi.quantity
            FROM basket_items AS bi
            JOIN baskets AS b ON b.basket_id = bi.basket_id
            JOIN items AS i ON i.item_id = bi.item_id
        """
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY b.basket_date, b.member_number, i.item_name"
        return self.database.execute(sql, parameters).fetchall()

    def add_item(self, member_number, basket_date, item_name, quantity):
        """Add units to the line, creating the member, basket or item as needed."""
        member_number, basket_date, item_name = self._validate_line(
            member_number, basket_date, item_name
        )
        self._validate_quantity(quantity)

        with self.database:
            self.database.execute(
                "INSERT INTO members (member_number) VALUES (?) ON CONFLICT DO NOTHING",
                (member_number,),
            )
            self.database.execute(
                "INSERT INTO items (item_name) VALUES (?) ON CONFLICT DO NOTHING",
                (item_name,),
            )
            self.database.execute(
                "INSERT INTO baskets (member_number, basket_date) VALUES (?, ?) ON CONFLICT DO NOTHING",
                (member_number, basket_date),
            )
            self.database.execute(
                """
                INSERT INTO basket_items (basket_id, item_id, quantity)
                SELECT b.basket_id, i.item_id, ?
                FROM baskets AS b
                JOIN items AS i ON i.item_name = ?
                WHERE b.member_number = ? AND b.basket_date = ?
                ON CONFLICT (basket_id, item_id) DO UPDATE
                SET quantity = basket_items.quantity + excluded.quantity
                """,
                (quantity, item_name, member_number, basket_date),
            )

    def set_item_quantity(self, member_number, basket_date, item_name, quantity):
        """Replace the quantity of an existing line and return whether it was found."""
        member_number, basket_date, item_name = self._validate_line(
            member_number, basket_date, item_name
        )
        self._validate_quantity(quantity)
        sql = """
            UPDATE basket_items
            SET quantity = ?
            WHERE basket_id = (
                SELECT basket_id FROM baskets WHERE member_number = ? AND basket_date = ?
            ) AND item_id = (
                SELECT item_id FROM items WHERE item_name = ?
            )
        """
        with self.database:
            result = self.database.execute(sql, (quantity, member_number, basket_date, item_name))
        return result.rowcount == 1

    def delete_item(self, member_number, basket_date, item_name):
        """Delete an item line and remove its basket if it becomes empty."""
        member_number, basket_date, item_name = self._validate_line(
            member_number, basket_date, item_name
        )
        sql = """
            DELETE FROM basket_items
            WHERE basket_id = (
                SELECT basket_id FROM baskets WHERE member_number = ? AND basket_date = ?
            ) AND item_id = (
                SELECT item_id FROM items WHERE item_name = ?
            )
        """
        with self.database:
            result = self.database.execute(sql, (member_number, basket_date, item_name))
            if result.rowcount != 1:
                return False
            self.database.execute("""
                DELETE FROM baskets
                WHERE member_number = ? AND basket_date = ?
                  AND NOT EXISTS (
                      SELECT 1 FROM basket_items AS bi WHERE bi.basket_id = baskets.basket_id
                  )
            """, (member_number, basket_date))
        return True

    @staticmethod
    def _validate_line(member_number, basket_date, item_name):
        member_number = member_number.strip()
        item_name = normalize_item_name(item_name)
        if not member_number or not item_name:
            raise ValueError("Member number and item name are required.")
        if date.fromisoformat(basket_date).isoformat() != basket_date:
            raise ValueError("The basket date must use YYYY-MM-DD.")
        return member_number, basket_date, item_name

    @staticmethod
    def _validate_quantity(quantity):
        if type(quantity) is not int or quantity <= 0:
            raise ValueError("Quantity must be a positive integer.")
