import argparse
from contextlib import closing
from datetime import date

from basket_database import connect_database
from basket_repository import BasketRepository


class BasketAnalytics:
    def __init__(self, database):
        self.database = database

    def summary(self):
        units, members, items, baskets = self.database.execute("""
            SELECT
                (SELECT COALESCE(SUM(quantity), 0) FROM basket_items),
                (SELECT COUNT(*) FROM members),
                (SELECT COUNT(*) FROM items),
                (SELECT COUNT(*) FROM baskets)
        """).fetchone()
        return {"item_records": units, "members": members, "items": items, "baskets": baskets}

    def item_frequency(self, *, least=False, limit=5):
        direction = "ASC" if least else "DESC"
        return self.database.execute(f"""
            SELECT i.item_name, SUM(bi.quantity) AS units
            FROM basket_items AS bi
            JOIN items AS i ON i.item_id = bi.item_id
            GROUP BY i.item_id
            ORDER BY units {direction}, i.item_name
            LIMIT ?
        """, (limit,)).fetchall()

    def monthly_activity(self):
        return self.database.execute("""
            SELECT substr(basket_date, 1, 7) AS month, COUNT(*) AS baskets
            FROM baskets
            GROUP BY month
            ORDER BY month
        """).fetchall()

    def basket_size_distribution(self):
        return self.database.execute("""
            WITH basket_sizes AS (
                SELECT b.basket_id, COALESCE(SUM(bi.quantity), 0) AS size
                FROM baskets AS b
                LEFT JOIN basket_items AS bi ON bi.basket_id = b.basket_id
                GROUP BY b.basket_id
            )
            SELECT size, COUNT(*) AS baskets
            FROM basket_sizes
            GROUP BY size
            ORDER BY size
        """).fetchall()

    def most_active_members(self, limit=5):
        return self.database.execute(f"""
            SELECT member_number, COUNT(*) AS basket_count
            FROM baskets
            GROUP BY member_number
            ORDER BY basket_count DESC, member_number
            LIMIT ?
        """, (limit,)).fetchall()

    def member_purchase_counts(self, member_number=None):
        """Return the member number, distinct baskets and total units purchased."""
        sql = """
            SELECT m.member_number,
                   COUNT(DISTINCT b.basket_id) AS basket_count,
                   COALESCE(SUM(bi.quantity), 0) AS units_purchased
            FROM members AS m
            LEFT JOIN baskets AS b ON b.member_number = m.member_number
            LEFT JOIN basket_items AS bi ON bi.basket_id = b.basket_id
        """
        parameters = ()
        if member_number is not None:
            sql += " WHERE m.member_number = ?"
            parameters = (member_number.strip(),)
        sql += " GROUP BY m.member_number ORDER BY basket_count DESC, m.member_number"
        return self.database.execute(sql, parameters).fetchall()


def main():
    parser = argparse.ArgumentParser(description="Show basket analytics or preview filtered item lines.")
    parser.add_argument("--member")
    parser.add_argument("--item")
    parser.add_argument("--from-date", type=date.fromisoformat, metavar="YYYY-MM-DD")
    parser.add_argument("--to-date", type=date.fromisoformat, metavar="YYYY-MM-DD")
    parser.add_argument("--member-purchases", action="store_true", help="Show basket and item counts by member.")
    args = parser.parse_args()
    if args.member_purchases and any(value is not None for value in (args.item, args.from_date, args.to_date)):
        parser.error("--member-purchases accepts only --member as an additional filter")
    if args.from_date and args.to_date and args.from_date > args.to_date:
        parser.error("--from-date must be on or before --to-date")

    with closing(connect_database()) as database:
        analytics = BasketAnalytics(database)
        if args.member_purchases:
            rows = analytics.member_purchase_counts(args.member)
            print(f"Matching members: {len(rows):,}")
            if rows:
                print("Member | Baskets | Item units")
                for row in rows:
                    print(*row, sep=" | ")
            return

        if any(value is not None for value in (args.member, args.item, args.from_date, args.to_date)):
            rows = BasketRepository(database).find_item_lines(
                member_number=args.member,
                item_name=args.item,
                start_date=args.from_date.isoformat() if args.from_date else None,
                end_date=args.to_date.isoformat() if args.to_date else None,
            )
            print(f"Matching item lines: {len(rows):,}")
            for row in rows[:10]:
                print(*row, sep=" | ")
            return

        print("Summary:", analytics.summary())
        print("Most purchased:", analytics.item_frequency())
        print("Least purchased:", analytics.item_frequency(least=True))
        print("Monthly activity:", analytics.monthly_activity())
        print("Basket size distribution:", analytics.basket_size_distribution())
        print("Most active members:", analytics.most_active_members())


if __name__ == "__main__":
    main()
