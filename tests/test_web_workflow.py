import csv
import unittest
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from web_app import create_app


class WebWorkflowTest(unittest.TestCase):
    def test_import_filter_recommend_chart_and_export(self):
        source = BytesIO(
            b"Member_number,Date,itemDescription\n"
            b"1808,21-07-2015,milk\n"
            b"1808,21-07-2015,milk\n"
            b"1808,21-07-2015,bread\n"
            b"2552,22-07-2015,milk\n"
            b"2552,22-07-2015,eggs\n"
        )
        with TemporaryDirectory() as folder:
            app = create_app(Path(folder) / "workflow.sqlite3")
            with app.test_client() as client:
                imported = client.post("/api/import", data={"file": (source, "sample.csv")})
                self.assertEqual(imported.status_code, 200)
                self.assertEqual(client.get("/api/overview").json["summary"], {
                    "baskets": 2, "item_records": 5, "items": 3, "members": 2,
                })

                filters = "member=1808&item=milk&from=2015-07-21&to=2015-07-21"
                records = client.get(f"/api/records?{filters}").json
                self.assertEqual(records["rows"], [["1808", "2015-07-21", "milk", 2]])
                self.assertEqual(records["total"], 1)

                recommendations = client.get("/api/recommendations?item=milk").json
                self.assertEqual(recommendations["related"], [["bread", 1], ["eggs", 1]])
                self.assertEqual(recommendations["pairs"], [["bread", "milk", 1], ["eggs", "milk", 1]])

                chart = client.get("/api/chart/top-items")
                self.assertEqual(chart.mimetype, "image/png")
                self.assertTrue(chart.data.startswith(b"\x89PNG\r\n\x1a\n"))

                exported = client.get(f"/api/export?{filters}")
                self.assertIn("filtered_basket_items.csv", exported.headers["Content-Disposition"])
                rows = csv.DictReader(StringIO(exported.data.decode("utf-8-sig")))
                self.assertEqual(list(rows), [{
                    "member_number": "1808", "basket_date": "2015-07-21",
                    "item_name": "milk", "quantity": "2",
                }])


class WebInputValidationTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        app = create_app(Path(folder) / "validation.sqlite3")
        self.client = app.test_client()
        self.record = {
            "member": "1808", "date": "2015-07-21", "item": "Baker's Bread", "quantity": 2,
        }
        for record in (self.record, {**self.record, "item": "milk"}):
            self.assertEqual(self.client.post("/api/records", json=record).status_code, 201)

    def test_item_filter_preserves_a_literal_apostrophe(self):
        response = self.client.get("/api/records", query_string={"item": "Baker's Bread"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["total"], 1)
        self.assertEqual(response.json["rows"], [["1808", "2015-07-21", "baker's bread", 2]])

    def test_invalid_quantity_and_date_range_leave_records_unchanged(self):
        before = self.client.get("/api/records").json["rows"]

        update = self.client.patch("/api/records", json={**self.record, "quantity": 0})
        self.assertEqual(update.status_code, 400)
        self.assertIn("positive whole-number quantity", update.json["error"])

        search = self.client.get("/api/records", query_string={"from": "2015-07-22", "to": "2015-07-21"})
        self.assertEqual(search.status_code, 400)
        self.assertIn("start date must be on or before", search.json["error"])
        self.assertEqual(self.client.get("/api/records").json["rows"], before)

    def test_malformed_replacement_csv_preserves_existing_records(self):
        before = self.client.get("/api/records").json["rows"]
        source = BytesIO(
            b"Member_number,Date,itemDescription\n"
            b"2552,22-07-2015,eggs\n"
            b"2552,31-02-2015,milk\n"
        )

        response = self.client.post("/api/import", data={"file": (source, "invalid.csv"), "replace": "yes"})

        self.assertEqual(response.status_code, 400)
        self.assertIn("invalid date", response.json["error"])
        self.assertEqual(self.client.get("/api/records").json["rows"], before)

    def test_invalid_page_returns_a_clear_error(self):
        for value in ("abc", "0", "-1", ""):
            with self.subTest(page=value):
                response = self.client.get("/api/records", query_string={"page": value})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json["error"], "Page number must be a positive integer.")

        self.assertEqual(self.client.get("/api/records").json["page"], 1)
        self.assertEqual(self.client.get("/api/records", query_string={"page": 2}).json["page"], 2)
