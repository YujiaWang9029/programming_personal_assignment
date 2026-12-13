# System verification and report evidence

The end-to-end menu run used a fresh copy of the source, schema and supplied CSV. The copy started with no SQLite database. The checks ran with Python 3.12 and Matplotlib 3.9.2, using the existing local environment. After testing, the original project database had the same SHA-256 hash as before the run.

## Bug fix report: removing the last item from a basket

**Problem.** A basket is identified by one registered member and one shopping date. When a user deleted its last product line, the application removed the row from `basket_items` but kept its parent row in `baskets`. The transaction search then returned no products while the overview, member activity and basket-size report still counted the empty basket.

**Code change.** [`BasketRepository.delete_item()`](../../basket_repository.py#L111) deletes the requested product row first. If the row exists, a second SQL statement checks whether that same member-and-date basket has any remaining product rows. The `NOT EXISTS` condition removes the parent basket only when no products remain. Both statements run inside one SQLite transaction. If the second statement fails, SQLite rolls back the item deletion. Registered members and product catalogue entries remain available for future transactions. Both the web interface and the CLI use this repository method.

**Reproduction.** In a test database, create one basket for a member on `2015-07-21` containing only one unit of `candy`. Delete that item in **Transactions** or with CLI option **5**. Open the overview or run the summary again.

| Observable result after deletion | Before the fix | After the fix |
| --- | --- | --- |
| Basket item query | No results | No results |
| Total baskets | Still 1 | 0 |
| Member's basket count | Still 1 | 0 |
| Basket-size distribution | One basket of size 0 | No baskets |

**Verification.** The four automated cases cover deleting a product while another product remains in the basket, deleting the last product, deleting a missing product, and rolling back if basket cleanup fails. The last-product and rollback tests failed on the original implementation. All four passed after the fix. Separate checks confirmed that the web API and CLI both show zero baskets and zero purchased units after deleting the sole product. A read-only query found no pre-existing empty baskets in the project database.

Run the [regression tests](../../tests/test_basket_deletion.py) from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## SQL parameters and input validation

The [record query](../../basket_repository.py#L34) builds SQL from predefined filter clauses and passes filter values separately to SQLite through `execute(sql, parameters)`. The item-name filter uses `i.item_name = ?`. This keeps the input in the query parameter rather than treating it as SQL syntax.

| Case | Expected and observed result |
| --- | --- |
| Add `Baker's Bread` and `milk` to the same basket, then filter for `Baker's Bread`. | The API returned `200` and only the normalised `baker's bread` row, with its apostrophe intact and a quantity of 2. |
| Update the quantity to zero or search with a start date after the end date. | Both requests returned `400`. Re-running the record query returned the original rows and quantities. |
| Replace the dataset using a CSV containing a valid row followed by an invalid date. | The upload returned `400`. The application rejected the CSV before replacing any database records, and the original rows remained queryable. |
| Supply a non-numeric, empty, zero or negative page number. | Before the fix, non-numeric and empty values silently fell back to page 1. After the fix, all invalid cases returned `400` with a clear error. Omitting the parameter still selected page 1, and an explicit page 2 was accepted. |

All nine automated tests passed after the pagination fix. The apostrophe case checks literal input and exact filtering behaviour. The code's parameter binding is the basis for the SQL injection prevention explanation.

## Executed checks

| Check | Input and expected behaviour | Observed result |
| --- | --- | --- |
| Fresh import and totals | Load the supplied CSV through menu option `1` and check the resulting dataset. | 38,765 item units, 14,963 baskets, 3,898 members and 167 items. SQLite reported no foreign-key violations. |
| Combined filter and SQL join | Look up `candy` for member `1808` on `2015-07-21`. The row should appear once. | One row with quantity `1`. A separate SQL query returned the same result. |
| Member counts | Look up `1808` and report baskets separately from purchased units. | 4 baskets and 10 units. The SQL example independently returned both values. |
| Add, update and delete | Add 2 units to the existing `candy` line, update it to 4, confirm the new quantity and delete that line. | The query returned 4 units after the update. Deleting the line succeeded. Repeating the deletion reported that no row matched. |
| Invalid input | Enter an unknown menu option, an invalid calendar date and a quantity of 0. | Each action displayed a validation message and returned to the menu. Chart generation before loading data also displayed a message. |
| Cancel and confirm refresh | Cancel a refresh after deleting `candy`, then explicitly confirm a fresh import. | Cancelling preserved the deletion. Confirming restored the supplied data and the original quantity of 1. |
| Small recommendation example | Check the three sample baskets, including `milk` twice in one basket. | `bread` co-occurred with `milk` in 2 baskets and `eggs` in 1. Both unordered pairs appeared once in the pair ranking. |
| Real-data recommendations | Request recommendations for `whole milk` and compare the global five-pair ranking with independent SQL. | The most common pair was `other vegetables` and `whole milk`, in 222 baskets. The SQL and Python global top five agreed. |
| Charts | Generate the popularity, monthly-trend and basket-size charts from the imported database. | Three valid PNG files were produced. The copies in the project were visually checked for readable labels and axes. |
| CSV exports | Export the one-row filter result, then export the complete cleaned dataset. | One filtered row and 38,006 complete basket-item rows. The quantities in the complete CSV sum to 38,765. The freshly generated files match the project exports byte for byte. |

## Evidence files

- [Transactions screenshot](web-transactions.jpg). Filtering by member `1808`, product `candy` and date `2015-07-21` returned one item line with quantity 1.
- [Recommendations screenshot](web-recommendations.jpg). The `whole milk` query returned `other vegetables` first at 222 shared baskets and `rolls/buns` second at 209. The global ranking appears alongside the item recommendations.
- [Reports screenshot](web-reports.jpg). The web page displays the three charts for item purchase frequency, monthly basket activity and basket size distribution.
- [Web workflow and input validation tests](../../tests/test_web_workflow.py). A small uploaded CSV verifies import, a combined filter, co-occurrence deduplication, chart generation and the filtered export. The same `unittest` command runs the input validation and deletion regression tests.
- [Menu inputs and actual output](menu_run.txt). Blank inputs were sent as Enter. The temporary folder path is displayed as `<staged project>`.
- [Example SQL](example_queries.sql) and [actual SQL output](sql_results.txt). The mutation example ran on a copy and used a rollback to restore the previous quantity.
- [Recommendation commands and actual outputs](recommendation_runs.txt).
- [Actual terminal screenshot](recommendations_terminal.png) supplied during development. It shows the small-sample and full-data recommendation runs. The final unified-menu run is documented separately in the transcript.
- [Filtered CSV](../filtered_basket_items.csv) and [complete cleaned CSV](../cleaned_basket_items.csv).

## Chart results for the report

| Figure | Example finding | Interpretation |
| --- | --- | --- |
| [Most purchased items](../charts/top_items.png) | `whole milk` was highest at 2,502 units, followed by `other vegetables` at 1,898. | The unit totals describe item demand in this dataset. |
| [Monthly basket activity](../charts/monthly_baskets.png) | May 2014 had 711 baskets and December 2015 had 539. | The chart describes recorded basket activity over time. The dataset contains no sales values. |
| [Basket size distribution](../charts/basket_sizes.png) | 10,080 of 14,963 baskets contained exactly two units, about 67.4%. | The typical recorded basket was small under the member-and-date grouping rule. |
