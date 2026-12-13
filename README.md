# Basket & Co.

Supermarket Basket Data Management and AI-Ready Analytics System

WM9QF-15 Programming for Artificial Intelligence — Individual Assignment

[简体中文](README.zh-CN.md)

## 1. Set up the project

Extract the project files together and open a terminal in the folder containing `web_app.py` and `requirements.txt`. Use Python **3.12**. SQLite is provided by Python. Flask runs the web interface and Matplotlib produces the charts.

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\web_app.py
```

**macOS or Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python web_app.py
```

## 2. Open the web application

Open [http://127.0.0.1:8765/](http://127.0.0.1:8765/) while the server is running. The application opens the project database at `data/supermarket.sqlite3`. If the overview is empty, choose **Manage data → Import dataset**, leave the CSV field blank and submit. This imports the supplied `data/Supermarket_dataset_PAI.csv`. Stop the server with **Ctrl+C**.

If port 8765 is in use, add `--port 8766` to the launch command and open [http://127.0.0.1:8766/](http://127.0.0.1:8766/). For a separate database where you can try edits, add `--db data/assessment-demo.sqlite3` to the launch command and import the supplied dataset in **Manage data**. A refresh that replaces existing rows requires selecting **Replace current records and manual changes**.

## 3. Quick checks for marking

| Page | What to try | Expected result after loading the supplied CSV |
| --- | --- | --- |
| **Overview** | Check the totals. | 38,765 product units, 14,963 baskets, 3,898 members and 167 product types. |
| **Transactions** | Filter by member `1808`, product `candy`, and set both dates to `2015-07-21`. | One item line with quantity 1. **Download CSV** exports that line. |
| **Recommendations** | Enter `whole milk` and choose **Find product pairings**. | `other vegetables` ranks first with 222 shared baskets, followed by `rolls/buns` with 209. The highest-ranked global pair is `other vegetables` and `whole milk`. |
| **Reports** | View the charts and search for member `1808` under **Member purchases**. | Three charts. The member has 4 baskets and purchased 10 units. |
| **Manage data** | Select **Download cleaned CSV**. | 38,006 basket-item rows. The `quantity` column sums to 38,765. |

Each basket is defined by one member and one date. Repeated item entries are preserved in purchase quantities. A product pair contributes at most once per basket to the recommendation count.

## 4. Command-line alternatives

Run these commands from the project root using the same virtual environment.

```powershell
.\.venv\Scripts\python.exe .\main.py
.\.venv\Scripts\python.exe .\item_recommendations.py --sample --pairs
.\.venv\Scripts\python.exe .\update_basket.py
```

On macOS or Linux, use `.venv/bin/python main.py`, `.venv/bin/python item_recommendations.py --sample --pairs` and `.venv/bin/python update_basket.py`.

In the menu, **1** imports the supplied CSV, **2** filters records, **3–5** change basket items, **6–9** display reports and recommendations, and **10–12** generate charts and CSV exports. Use `main.py --db ":memory:"` for a disposable database, then select **1** and press Enter to load the CSV. The sample ranking returns `[('bread', 'milk', 2), ('eggs', 'milk', 1)]`. The CRUD demonstration uses its own in-memory database.

## 5. Automated checks

Run from the project root after installing the dependencies:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS or Linux, use `.venv/bin/python -m unittest discover -s tests -v`. The nine tests use temporary databases and cover deletion, transaction rollback, CSV import, filtering and literal product names, input validation, recommendations, chart generation and filtered export.

## 6. Files and evidence

| Location | Contents |
| --- | --- |
| `*.py`, `web/`, `requirements.txt` | Python source, web interface and dependencies. Keep the directory structure intact. |
| `data/Supermarket_dataset_PAI.csv`, `schema.sql` | Supplied data and database schema. The program can rebuild the SQLite database from these files. |
| [`outputs/charts/`](outputs/charts/) and [cleaned CSV](outputs/cleaned_basket_items.csv) | The three charts and complete cleaned export. |
| [Verification notes](outputs/evidence/verification.md) | Test results, sample SQL and outputs, and screenshots of the web and terminal interfaces. |

The homepage layout draws on [Tesco Groceries](https://www.tesco.com/shop/en-GB/). The homepage photograph was generated with ImageGen for this project.
