import argparse
import sqlite3
from contextlib import closing
from datetime import date
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from flask import Flask, abort, g, jsonify, request, send_file, send_from_directory
from werkzeug.exceptions import HTTPException

from basket_analytics import BasketAnalytics
from basket_charts import save_basket_sizes, save_monthly_activity, save_popular_items
from basket_database import DEFAULT_DB, connect_database, import_baskets, initialize_database
from basket_export import export_item_lines
from basket_repository import BasketRepository
from data_loader import DEFAULT_CSV, load_baskets
from item_recommendations import build_cooccurrence_graph, most_common_pairs, recommend_items


WEB_DIR = Path(__file__).resolve().parent / "web"
CHART_LOCK = Lock()
PAGE_SIZE = 20


def validate_date(value):
    if not isinstance(value, str):
        raise ValueError("Use a date in YYYY-MM-DD format.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("Use a valid date in YYYY-MM-DD format.") from error
    if parsed.isoformat() != value:
        raise ValueError("Use a date in YYYY-MM-DD format.")
    return value


def record_filters():
    filters = {
        "member_number": request.args.get("member", "").strip() or None,
        "item_name": request.args.get("item", "").strip() or None,
        "start_date": request.args.get("from", "").strip() or None,
        "end_date": request.args.get("to", "").strip() or None,
    }
    start, end = filters["start_date"], filters["end_date"]
    for value in (start, end):
        if value is not None:
            validate_date(value)
    if start and end and start > end:
        raise ValueError("The start date must be on or before the end date.")
    return filters


def create_app(database_path=DEFAULT_DB):
    app = Flask(__name__, static_folder=str(WEB_DIR), static_url_path="/assets")
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
    with closing(connect_database(database_path)) as connection:
        initialize_database(connection)

    def database():
        if "database" not in g:
            g.database = connect_database(database_path)
        return g.database

    @app.teardown_appcontext
    def close_database(_error):
        connection = g.pop("database", None)
        if connection is not None:
            connection.close()

    @app.errorhandler(ValueError)
    @app.errorhandler(UnicodeError)
    def invalid_input(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    @app.errorhandler(sqlite3.Error)
    def database_error(error):
        app.logger.warning("SQLite operation failed: %s", error)
        return jsonify(error="The database could not complete this operation. Please try again."), 503

    @app.get("/")
    def home():
        return send_from_directory(WEB_DIR, "index.html")

    @app.get("/api/overview")
    def overview():
        connection = database()
        first, last = connection.execute("SELECT MIN(basket_date), MAX(basket_date) FROM baskets").fetchone()
        items = [name for (name,) in connection.execute("SELECT item_name FROM items ORDER BY item_name")]
        return jsonify(summary=BasketAnalytics(connection).summary(), dates=[first, last], items=items)

    @app.get("/api/records")
    def records():
        page_error = "Page number must be a positive integer."
        try:
            page = int(request.args.get("page", "1"))
        except ValueError as error:
            raise ValueError(page_error) from error
        if page < 1:
            raise ValueError(page_error)
        rows = BasketRepository(database()).find_item_lines(**record_filters())
        first = (page - 1) * PAGE_SIZE
        return jsonify(rows=rows[first:first + PAGE_SIZE], total=len(rows), page=page, page_size=PAGE_SIZE)

    @app.route("/api/records", methods=["POST", "PATCH", "DELETE"])
    def change_record():
        payload = request.get_json()
        if not isinstance(payload, dict):
            raise ValueError("Send a record with member, date and item fields.")
        member, item = payload.get("member"), payload.get("item")
        if not isinstance(member, str) or not isinstance(item, str) or not member.strip() or not item.strip():
            raise ValueError("Enter a member number and an item name.")
        basket_date = validate_date(payload.get("date"))
        repository = BasketRepository(database())
        if request.method == "DELETE":
            changed = repository.delete_item(member, basket_date, item)
            message = "Basket item removed."
        else:
            quantity = payload.get("quantity")
            if type(quantity) is not int or not 1 <= quantity <= 2_147_483_647:
                raise ValueError("Enter a positive whole-number quantity up to 2,147,483,647.")
            if request.method == "POST":
                repository.add_item(member, basket_date, item, quantity)
                return jsonify(message="Basket item added."), 201
            changed = repository.set_item_quantity(member, basket_date, item, quantity)
            message = "Quantity updated."
        if not changed:
            abort(404, description="No matching item was found in that basket.")
        return jsonify(message=message)

    @app.get("/api/recommendations")
    def recommendations():
        item = request.args.get("item", "whole milk").strip()
        if not item:
            raise ValueError("Enter an item name.")
        graph = build_cooccurrence_graph(BasketRepository(database()).iter_basket_items())
        return jsonify(related=recommend_items(graph, item), pairs=most_common_pairs(graph))

    @app.get("/api/reports")
    def reports():
        analytics = BasketAnalytics(database())
        return jsonify(
            top=analytics.item_frequency(), least=analytics.item_frequency(least=True),
            active=analytics.most_active_members(),
            members=analytics.member_purchase_counts(request.args.get("member") or None)[:20],
        )

    @app.get("/api/chart/<name>")
    def chart(name):
        analytics = BasketAnalytics(database())
        charts = {
            "top-items": (save_popular_items, lambda: analytics.item_frequency(limit=10)),
            "monthly": (save_monthly_activity, analytics.monthly_activity),
            "basket-sizes": (save_basket_sizes, analytics.basket_size_distribution),
        }
        if name not in charts:
            abort(404, description="Chart not found.")
        save_chart, select_rows = charts[name]
        rows = select_rows()
        if not rows:
            abort(404, description="Import data before viewing this chart.")
        with TemporaryDirectory() as folder, CHART_LOCK:
            image = save_chart(rows, Path(folder)).read_bytes()
        return send_file(BytesIO(image), mimetype="image/png", download_name=f"{name}.png", max_age=0)

    @app.get("/api/export")
    def export():
        filters = record_filters()
        rows = BasketRepository(database()).find_item_lines(**filters)
        if not rows:
            abort(404, description="There are no matching records to export.")
        filename = "filtered_basket_items.csv" if any(filters.values()) else "cleaned_basket_items.csv"
        with TemporaryDirectory() as folder:
            path = Path(folder) / filename
            export_item_lines(path, rows)
            data = path.read_bytes()
        return send_file(BytesIO(data), mimetype="text/csv", as_attachment=True, download_name=filename)

    @app.post("/api/import")
    def import_csv():
        upload = request.files.get("file")
        if upload and upload.filename:
            with TemporaryDirectory() as folder:
                path = Path(folder) / "uploaded.csv"
                upload.save(path)
                baskets = load_baskets(path)
        else:
            baskets = load_baskets(DEFAULT_CSV)
        if not baskets:
            raise ValueError("The CSV contains no basket records.")
        replace = request.form.get("replace") == "yes"
        import_baskets(database(), baskets, replace=replace)
        return jsonify(message=f"Imported {len(baskets):,} shopping baskets.")

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the local Basket & Co. web dashboard.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--port", type=int, default=8765)
    arguments = parser.parse_args()
    create_app(arguments.db).run(host="127.0.0.1", port=arguments.port)
