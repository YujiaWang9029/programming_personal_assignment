import sqlite3
import unittest

from basket_analytics import BasketAnalytics
from basket_database import connect_database, import_initial_baskets
from basket_repository import BasketRepository


class BasketDeletionTests(unittest.TestCase):
    def setUp(self):
        self.database = connect_database(":memory:")
        self.addCleanup(self.database.close)
        import_initial_baskets(self.database, {
            ("1808", "2015-07-21"): ["candy", "candy", "rolls/buns"],
            ("1808", "2015-07-22"): ["candy"],
            ("2552", "2015-07-21"): ["whole milk"],
        })
        self.repository = BasketRepository(self.database)
        self.analytics = BasketAnalytics(self.database)

    def test_deleting_one_line_keeps_the_basket_and_other_records(self):
        self.assertTrue(self.repository.delete_item("1808", "2015-07-21", "candy"))
        self.assertEqual(self.repository.get_basket_items("1808", "2015-07-21"), [("rolls/buns", 1)])
        self.assertEqual(self.repository.get_basket_items("1808", "2015-07-22"), [("candy", 1)])
        self.assertEqual(self.analytics.summary()["baskets"], 3)

    def test_deleting_the_last_line_removes_the_basket_from_analytics(self):
        self.assertTrue(self.repository.delete_item("2552", "2015-07-21", "whole milk"))

        self.assertEqual(self.analytics.summary(), {
            "item_records": 4, "members": 2, "items": 3, "baskets": 2,
        })
        self.assertEqual(self.analytics.basket_size_distribution(), [(1, 1), (3, 1)])
        self.assertEqual(self.analytics.most_active_members(), [("1808", 2)])
        self.assertEqual(self.analytics.monthly_activity(), [("2015-07", 2)])
        self.assertEqual(self.analytics.member_purchase_counts("2552"), [("2552", 0, 0)])
        self.assertEqual(self.database.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_deleting_a_missing_line_leaves_statistics_unchanged(self):
        before = self.analytics.summary()
        self.assertFalse(self.repository.delete_item("1808", "2015-07-21", "whole milk"))
        self.assertEqual(self.analytics.summary(), before)

    def test_failed_basket_cleanup_rolls_back_item_deletion(self):
        self.database.execute("""
            CREATE TRIGGER block_basket_delete
            BEFORE DELETE ON baskets
            BEGIN
                SELECT RAISE(ABORT, 'simulated basket deletion failure');
            END
        """)

        with self.assertRaises(sqlite3.IntegrityError):
            self.repository.delete_item("2552", "2015-07-21", "whole milk")

        self.assertEqual(self.repository.get_basket_items("2552", "2015-07-21"), [("whole milk", 1)])
        self.assertEqual(self.analytics.summary()["baskets"], 3)
        self.assertEqual(self.analytics.summary()["item_records"], 5)
