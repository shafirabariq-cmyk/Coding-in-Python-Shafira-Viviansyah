# Design Rationale

## Cleaning decision: a duplicated id rejects every row that has it

When two rows share an id (`T120` twice in `data/invalid_transactions.csv`), both rows are reported as invalid with the reason `duplicate id T120`, and neither is counted.

I considered keeping the first row, which is what Release 1 does. I rejected that because the two T120 rows have different dates and amounts (10.00 on 2026-10-01, 12.00 on 2026-10-02), and nothing in the file says which one is correct. Keeping the first would be a silent guess, and the brief asks not to correct ambiguous values silently. Rejecting both makes the problem visible: the user sees both line numbers and can fix the file. The cost is that totals are lower until the file is corrected (listed in the README's known limitations).

The same principle decides what is cleaned and what is rejected. Extra spaces and letter case are cleaned (` EXPENSE ` → `expense`, `eur` → `EUR`) because there is only one possible meaning. A misspelled category such as `fod` is rejected, because guessing could be wrong. Columns are matched by name, never by position, so a file without a header row is rejected (`Missing columns: ...`) instead of its first row being read as column names.

The input file is never changed. Invalid rows stay in the file; they are only reported (line number and reason) and excluded from the analysis. Tests TC10 and TC20 compare the file's bytes before and after `analyze` and `export`.

## Architectural choice: one validation module, separate pandas modules

Release 2 adds three modules, each with one job:

- `loader.py` reads the CSV with pandas, checks the columns and splits the rows into `valid_df` and `invalid_df` (with `row` and `reason` columns).
- `analysis.py` takes `valid_df` and returns new DataFrames: overview, monthly summary, expense ranking with percentages, and the filtered view. It has no `print` and no file access.
- `export.py` writes the reports and refuses to overwrite the input file.

`cli.py` only parses commands and prints. This keeps every calculation testable with pytest without running the terminal app.

The row checks are not rewritten in pandas. `loader.py` calls `validate_row()` from `validation.py`, the cleaning module from Release 1. So the `add` command and the `analyze` command apply exactly the same rules and messages, and one fix reaches both: when I added the check that rejects `inf` and `nan`, it applied to `add`, to the Release 1 loader and to `analyze` at once. The trade-off is that rows are validated one at a time (a loop instead of a vectorised pandas operation), which is fine for a personal budget file. All the analysis itself uses pandas operations: boolean filtering, a derived `year_month` column, `groupby` by currency, and `transform("sum")` for the denominator of each category's share.

Two smaller decisions follow the same separation:

- Every `groupby` includes `currency`, so amounts in different currencies are never added together.
- A percentage that cannot be calculated (total expenses 0) is stored as `NaN` in the DataFrame, so the column stays numeric, and it is shown as `N/A` only when printed (`format_percentage`).

Known gap: the Release 1 `storage.py` still keeps the first duplicate and drops invalid rows when `add` or `undo` saves `data/transactions.csv`. I kept Release 1 unchanged and documented this; the Release 2 commands are read-only.
