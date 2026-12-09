# System verification and report evidence

The end-to-end menu run used a fresh copy of the source, schema and supplied CSV. The copy started with no SQLite database. The checks ran with Python 3.12 and Matplotlib 3.9.2, using the existing local environment. After testing, the original project database had the same SHA-256 hash as before the run.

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
