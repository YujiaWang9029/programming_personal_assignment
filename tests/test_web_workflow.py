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
