# Personal Budget Manager (Release 2)

A command-line app for personal income and expenses.

- **Release 2 (pandas analysis):** reads any transactions CSV file, checks its quality, reports invalid rows with the reason, and produces an overview, a monthly summary, an expense ranking with category percentages, and a filtered view. The monthly summary and the expense ranking can be exported as CSV files.
- **Release 1 (recording):** add, list, report and undo transactions stored in `data/transactions.csv`.

Amounts in different currencies are never added together: every total and every percentage is calculated separately for each currency.

**Submitted commit:** `2d5fe83`
## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.14 or newer (as set in `pyproject.toml`). `uv sync` installs pandas and pytest.

```bash
cd budget-manager
uv sync
```

Run every command from the `budget-manager/` folder.

## Commands

| Task | Command |
|---|---|
| Analyse a supplied file | `uv run budget-manager analyze data/sample_transactions.csv` |
| Filter by year-month and category | `uv run budget-manager filter data/sample_transactions.csv --month 2026-09 --category food` |
| Filter by year-month only | `uv run budget-manager filter data/sample_transactions.csv --month 2026-10` |
| Filter by category only | `uv run budget-manager filter data/sample_transactions.csv --category food` |
| Export the reports | `uv run budget-manager export data/sample_transactions.csv --out-dir reports` |
| Help | `uv run budget-manager --help` or `uv run budget-manager analyze --help` |

`analyze`, `filter` and `export` only read the input file; they never change it.

### Analyse a file

```
$ uv run budget-manager analyze data/sample_transactions.csv
Loaded data/sample_transactions.csv: 24 valid, 0 invalid row(s).

Overview (per currency)
currency  transactions     income  expenses    balance
     EUR            17    3200.00   2249.70     950.30
     IDR             5 6000000.00 375000.00 5625000.00
     USD             2     100.00    320.00    -220.00

Monthly summary
year_month currency     income  expenses    balance
   2026-09      EUR    1700.00   1157.70     542.30
   2026-09      IDR 3000000.00 325000.00 2675000.00
   2026-10      EUR    1500.00   1092.00     408.00
   2026-10      IDR 3000000.00  50000.00 2950000.00
   2026-10      USD     100.00    320.00    -220.00

Expense ranking and share of expenses
Denominator: total expenses in the same currency.

EUR: total expenses 2249.70
   category  total_expenses  share
    tuition         1800.00 80.01%
       food          130.20  5.79%
    holiday          120.00  5.33%
   shopping          105.00  4.67%
electricity           79.50  3.53%
      other           15.00  0.67%

IDR: total expenses 375000.00
category  total_expenses  share
shopping       250000.00 66.67%
    food       125000.00 33.33%

USD: total expenses 320.00
category  total_expenses   share
 holiday          320.00 100.00%
```

The share of a category is `category expenses / total expenses in the same currency × 100`. If a currency has income but no expenses, its denominator is 0 and the output shows `<currency>: total expenses 0.00, share N/A` instead of dividing by zero.

### A file with invalid rows

Invalid rows are listed with their line number in the file (the header is line 1) and the reason. Only the valid rows are analysed. The file itself is not changed.

```
$ uv run budget-manager analyze data/invalid_transactions.csv
Loaded data/invalid_transactions.csv: 2 valid, 14 invalid row(s).

Invalid rows (14), not analysed; the file is not changed:
  Row 3 (T102): date must be a real date in YYYY-MM-DD format.
  Row 4 (T103): amount must be greater than 0.
  Row 5 (T104): amount must be greater than 0.
  Row 6 (T105): amount must be a number, e.g. 18.50.
  Row 7 (T106): amount must be a finite number.
  Row 8 (T107): amount must be a finite number.
  Row 9 (T108): kind must be income or expense.
  Row 10 (T109): category must be one of: food, tuition, holiday, shopping, electricity, salary, other.
  Row 11 (T110): currency must be one of: EUR, USD, IDR.
  Row 12 (T120): duplicate id T120
  Row 13 (T120): duplicate id T120
  Row 14 (T115): missing value for: date.
  Row 15 (X01): id must look like T001.
  Row 16 (T01a): id must look like T001.

Overview (per currency)
currency  transactions  income  expenses  balance
     EUR             2 1500.00     12.00  1488.00
...
```

### Filter transactions

`--month` and `--category` can be used together or on their own. `--category` accepts any letter case (`Food` becomes `food`) but never guesses a misspelled name.

```
$ uv run budget-manager filter data/sample_transactions.csv --month 2026-09 --category food
Loaded data/sample_transactions.csv: 24 valid, 0 invalid row(s).

4 transaction(s) match the filter:
  id       date    kind category   amount currency
T003 2026-09-04 expense     food    18.50      EUR
T004 2026-09-06 expense     food    22.80      EUR
T007 2026-09-12 expense     food    13.00      EUR
T012 2026-09-25 expense     food 75000.00      IDR

Totals (per currency)
currency  transactions  income  expenses   balance
     EUR             3    0.00     54.30    -54.30
     IDR             1    0.00  75000.00 -75000.00
```

```
$ uv run budget-manager filter data/sample_transactions.csv --month 2027-01
Loaded data/sample_transactions.csv: 24 valid, 0 invalid row(s).
No transactions match the filter.
```

### Export the reports

```
$ uv run budget-manager export data/sample_transactions.csv --out-dir reports
Loaded data/sample_transactions.csv: 24 valid, 0 invalid row(s).
Saved: reports/monthly_summary.csv
Saved: reports/expense_ranking.csv
```

The folder is created if it does not exist (default: `reports`). The exported examples are committed in `reports/`:

`reports/monthly_summary.csv`

```
year_month,currency,income,expenses,balance
2026-09,EUR,1700.00,1157.70,542.30
2026-09,IDR,3000000.00,325000.00,2675000.00
2026-10,EUR,1500.00,1092.00,408.00
2026-10,IDR,3000000.00,50000.00,2950000.00
2026-10,USD,100.00,320.00,-220.00
```

`reports/expense_ranking.csv` (`percentage_of_currency_expenses` uses the same denominator as above)

```
currency,category,total_expenses,percentage_of_currency_expenses
EUR,tuition,1800.00,80.01
EUR,food,130.20,5.79
EUR,holiday,120.00,5.33
EUR,shopping,105.00,4.67
EUR,electricity,79.50,3.53
EUR,other,15.00,0.67
IDR,shopping,250000.00,66.67
IDR,food,125000.00,33.33
USD,holiday,320.00,100.00
```

Export refuses to run if one of the report files would replace the input file (`Error: Export would overwrite the input file: ...`), and nothing is written.

### Error messages and exit codes

| Situation | Message | Exit code |
|---|---|---|
| File does not exist | `Error: File not found: <path>` | 1 |
| A required column is missing (or there is no header row) | `Error: Missing columns: <names>` | 1 |
| Export would replace the input file | `Error: Export would overwrite the input file: <path>` | 1 |
| Wrong `--month` or `--category` | e.g. `argument --month: month must be YYYY-MM, e.g. 2026-09` | 2 |
| File has a header but no rows | `No transactions to analyse.` | 0 |
| Every row is invalid | `No valid transactions to analyse.` | 0 |
| Filter matches nothing | `No transactions match the filter.` | 0 |

No error shows a Python traceback.

### Record transactions (Release 1)

These commands work on `data/transactions.csv`, which is created on the first save. To start from the sample data: `cp data/sample_transactions.csv data/transactions.csv`.

```
$ uv run budget-manager add --kind expense --category Food --amount 12.30 --currency eur --date 2026-11-24
Saved: T025  2026-11-24  expense  food              12.30 EUR

$ uv run budget-manager add --kind expense --category gym --amount 5 --currency EUR
budget-manager add: error: argument --category: category must be one of: food, tuition, holiday, shopping, electricity, salary, other.

$ uv run budget-manager report
Balance per currency:
EUR  income 3200.00 | expense 2262.00 | balance 938.00
IDR  income 6000000.00 | expense 375000.00 | balance 5625000.00
USD  income 100.00 | expense 320.00 | balance -220.00
...
```

Other commands: `uv run budget-manager list`, `uv run budget-manager undo`, and `uv run budget-manager` with no command for the interactive menu.

## Validation rules

The same rules (`src/budget_manager/validation.py`) are used by the Release 1 commands and the Release 2 analysis.

| Field | Rule |
|---|---|
| columns | `id, date, kind, category, amount, currency` must all exist. Columns are matched by name, not by position, so their order does not matter; names are case-sensitive. A file without a header row is rejected. |
| `id` | `T` followed by digits, e.g. `T001` |
| `date` | a real date in `YYYY-MM-DD` format; an empty date is invalid (never replaced by today) |
| `kind` | `income` or `expense` |
| `category` | `food, tuition, holiday, shopping, electricity, salary, other` |
| `amount` | a finite number greater than 0 (`0`, `-3.00`, `abc`, `inf`, `nan` are invalid) |
| `currency` | `EUR, USD, IDR` |
| duplicate ids | every row that shares an id is invalid, because the program cannot know which one is correct |

Extra spaces and letter case are cleaned (` EXPENSE ` → `expense`, `eur` → `EUR`). Misspelled values such as `fod` are rejected, never guessed. Invalid rows are reported, excluded from the analysis and left untouched in the file.

## Sample data

Two sample files are included in `data/`. The analysis commands never modify them.

**`data/sample_transactions.csv`**: 24 valid transactions (T001–T024):

- two months: September and October 2026
- income and expenses
- seven categories: salary, tuition, food, shopping, electricity, holiday, other
- three currencies: EUR, IDR, USD (USD appears only in October)

**`data/invalid_transactions.csv`**: 16 rows covering the invalid cases. Each row tests one rule:

| Row id | Problem | Reason reported by `analyze` |
|---|---|---|
| T102 | impossible date `2026-13-40` | date must be a real date in YYYY-MM-DD format. |
| T103, T104 | amount `-3.00` and `0` | amount must be greater than 0. |
| T105 | amount `abc` | amount must be a number, e.g. 18.50. |
| T106, T107 | amount `inf` and `nan` | amount must be a finite number. |
| T108 | kind `transfer` | kind must be income or expense. |
| T109 | category `gym` | category must be one of: ... |
| T110 | currency `GBP` | currency must be one of: EUR, USD, IDR. |
| T120 (×2) | duplicate id | duplicate id T120 (both rows rejected) |
| T115 | empty date | missing value for: date. |
| X01, T01a | wrong id format | id must look like T001. |

It also contains two valid rows: T101, and T116 (` EXPENSE `, `Food`, `eur`), which is accepted after trimming spaces and fixing letter case.

## Test

```bash
uv run pytest -v
```

88 tests: 19 for Release 1 (`tests/test_budget.py`) and 69 for Release 2 (`tests/test_analysis.py`). Every Release 2 test is labelled with the test case it checks (TC01–TC29). Expected values were calculated by hand from the sample files before the code was written.

| Required test | Test | Expected result |
|---|---|---|
| Normal summary | `test_overview_totals` (TC11) | EUR: 3 transactions, income 1500.00, expenses 918.50, balance 581.50 |
| Filter | `test_filter_by_month_and_category` (TC17) | T003, T004, T007, T012; EUR expenses 54.30, IDR expenses 75000.00 |
| Boundary | `test_missing_percentage_is_shown_as_na`, `test_cli_shows_na_for_currency_without_expenses` (TC16) | a currency with no expenses shows `N/A`, never `nan%` |
| Invalid data | `test_invalid_file_keeps_only_valid_rows`, `test_each_invalid_row_has_its_reason` (TC05–TC09, TC21, TC22) | 2 valid rows (T101, T116), 14 invalid, each with its reason |
| Export / read-back | `test_export_then_read_back` (TC19) | both files exist, columns as above, values read back equal the in-memory report |

Other tests cover a missing file, a missing column, a file without a header, an empty file, a month with no expenses (`0.00`), currencies never being added together, filters by month only and by category only, invalid `--month` values, refusing to overwrite the input file, and the input file staying byte-for-byte unchanged.

## Interpretation

- **Most of my EUR spending is tuition.** I paid 900.00 EUR tuition in September and again in October, so 1800.00 out of 2249.70 EUR (80.01%). Everything else together is less than 20%. Spending less on food or shopping would barely change my EUR balance.
- **I spent more USD than I earned in October.** I got 100.00 USD and spent 320.00 USD on a holiday, so my USD balance for October is -220.00. My IDR balance was positive in both months (2,675,000.00 and 2,950,000.00), but that does not cover the USD gap, because the app does not convert between currencies.

**Limitation:** the app has no currency conversion, so it cannot tell me if I was positive or negative overall in a month. Also, if an id appears twice in the file, both rows are left out, so the totals are too low until I fix the file.

## Project structure

```
budget-manager/
├── README.md, DESIGN.md, AI_DISCLOSURE.md, ACCEPTANCE_CRITERIA.md
├── data/
│   ├── sample_transactions.csv   # 24 valid rows (Sep–Oct 2026, EUR/IDR/USD)
│   └── invalid_transactions.csv  # 14 invalid + 2 valid rows, one case per rule
├── reports/                      # exported examples (monthly_summary.csv, expense_ranking.csv)
├── src/budget_manager/
│   ├── models.py       # transaction schema, id generation
│   ├── validation.py   # all input rules and error messages (used by both releases)
│   ├── loader.py       # Release 2: CSV -> DataFrame, column check, valid/invalid split
│   ├── analysis.py     # Release 2: overview, monthly summary, ranking, filter (pandas)
│   ├── export.py       # Release 2: CSV export with overwrite protection
│   ├── services.py     # Release 1: add, sort, summarize, undo (no I/O)
│   ├── storage.py      # Release 1: CSV load/save of data/transactions.csv
│   └── cli.py          # commands, menu and printing
└── tests/
    ├── test_budget.py    # Release 1
    └── test_analysis.py  # Release 2
```

## Known limitations

- No currency conversion: totals and percentages are only meaningful within one currency.
- A currency without expenses does not appear in `expense_ranking.csv`; its share is shown as `N/A` only in the terminal output of `analyze`.
- When an id is duplicated, all its rows are excluded, so totals can be lower than the real amount until the file is corrected.
- Column names must match exactly (`Currency` or ` currency` is reported as a missing column).
- Only the listed categories and currencies are accepted, and dates must be `YYYY-MM-DD`.
- Rows are validated one by one, which is fine for a personal budget but would be slow for very large files.
- Release 1 commands (`add`, `undo`, the menu) rewrite `data/transactions.csv` without the invalid rows they skipped, and for a duplicated id they keep the first row instead of rejecting both. The Release 2 analysis commands do not have this problem: they only read the file.
- Paths such as `data/transactions.csv` and the default `reports` folder are relative to the current folder, so run the app from `budget-manager/`.

## Release history

- **Release 1** (git tag `release-1`): add, list, report and undo; CSV storage; input validation.
- **Release 2**: pandas analysis (overview, monthly summary, expense ranking with percentages, filter), CSV export, schema checks, stricter validation (`inf` and `nan` rejected, all duplicate rows rejected), Release 2 test suite.
