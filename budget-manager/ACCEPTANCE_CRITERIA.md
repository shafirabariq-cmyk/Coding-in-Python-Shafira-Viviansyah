# Budget Manager: Acceptance Criteria

Scope: a command-line (CLI) app.

- **Release 1** (AC1–AC16): add, list, report transactions + save/load to CSV, with validation at entry points.
- **Release 2** (AC17–AC33): pandas analysis of any transactions CSV file, with data-quality checks, filters and CSV export. Each Release 2 criterion names the test cases (TCxx) that check it in `tests/test_analysis.py`.

## Transaction schema

| Field | Type | Allowed values | Example |
|---|---|---|---|
| `id` | str | Auto-generated, unique, `T` + 3 digits | `T001` |
| `date` | str | ISO `YYYY-MM-DD`, must be a real date | `2026-09-04` |
| `kind` | str | `income` or `expense` | `expense` |
| `category` | str | `food`, `tuition`, `holiday`, `shopping`, `electricity`, `salary`, `other` | `food` |
| `amount` | float | Greater than 0 | `18.50` |
| `currency` | str | `EUR`, `USD`, `IDR` | `EUR` |

All six fields are always present (no optional fields).

**Input cleaning policy:** leading/trailing spaces are removed. `kind` and `category` are lowercased (`Food` becomes `food`), `currency` is uppercased (`eur` becomes `EUR`). Anything still not in the allowed list is rejected, never silently corrected.

## Add transaction

**AC1. Valid transaction (normal case)**
- Given the user chooses "Add transaction"
- When they enter `kind=expense, category=food, amount=18.50, currency=EUR, date=2026-09-04`
- Then the transaction is stored with the next id (`T001` if it is the first) and appears in "List transactions".

**AC2. Default date**
- Given the prompt `Date (YYYY-MM-DD, Enter = today):`
- When the user presses Enter without typing
- Then the date is set to today's date in ISO format (e.g. `2026-11-24`).

**AC3. Invalid date**
- When the user enters `2026-13-40` or `04/09/2026`
- Then the app shows `Error: date must be a real date in YYYY-MM-DD format.` and asks again.

**AC4. Invalid amount**

| Input | Expected output |
|---|---|
| `0` | `Error: amount must be greater than 0.` |
| `-5` | `Error: amount must be greater than 0.` |
| `abc` | `Error: amount must be a number, e.g. 18.50.` |
| (empty) | `Error: amount must be a number, e.g. 18.50.` |
| `inf`, `nan` (added in Release 2) | `Error: amount must be a finite number.` |

After an error, the app asks again; it does not crash or return to the menu.

**AC5. Category not in the list**
- When the user enters `gym`
- Then the app shows `Error: category must be one of: food, tuition, holiday, shopping, electricity, salary, other.`
- When the user enters `Food`, it is accepted and stored as `food`.

**AC6. Currency not in the list**
- When the user enters `GBP`
- Then the app shows `Error: currency must be one of: EUR, USD, IDR.`
- When the user enters `eur`, it is accepted and stored as `EUR`.

**AC7. Invalid kind**
- When the user enters `transfer`
- Then the app shows `Error: kind must be income or expense.`

## List transactions

**AC8. List all**
- Given 3 saved transactions
- When the user chooses "List transactions"
- Then all 3 are shown, one per line, with all six fields, sorted by date.

**AC9. Empty list**
- Given no transactions
- When the user chooses "List transactions"
- Then the app shows `No transactions yet.`

## Report

**AC10. Balance per currency (never mixed)**
- Given: income 1000 EUR, expense 18.50 EUR, expense 50000 IDR
- When the user chooses "Report"
- Then the app shows, per currency:
```
EUR  income 1000.00 | expense 18.50    | balance 981.50
IDR  income 0.00    | expense 50000.00 | balance -50000.00
```
- Amounts in different currencies are never added together.

**AC11. Expense breakdown by category**
- The report also shows total expense per category, separately for each currency (e.g. `EUR food 18.50`).

**AC12. Report with no data**
- Given no transactions, the report shows `No transactions yet.` and does not crash.

## Save and load

**AC13. Round-trip**
- Given transactions were saved to `data/transactions.csv`
- When the user quits and starts the app again
- Then "List transactions" shows exactly the same transactions (same ids, values, and types; `amount` is a float again, not text).

**AC14. Missing file**
- Given the data file does not exist (first run)
- When the app starts
- Then it starts with an empty list and no error.

**AC15. Invalid rows in the file**
- Given a CSV where row 4 has amount `-3`
- When the file is loaded
- Then row 4 is skipped, the app shows `Row 4: amount must be greater than 0.`, and all valid rows are loaded.

**AC16. New ids continue after loading**
- Given the loaded file's highest id is `T007`
- When the user adds a transaction
- Then it gets `T008` (no duplicate ids).

## Out of scope for Release 1 (known limitations)

- Filtering by category, currency, or date range (Release 2 adds filtering by year-month and category: AC30)
- Export to PDF
- Currency conversion between EUR/USD/IDR
- Editing or deleting transactions (undo is the stretch challenge)

---

# Release 2: pandas analysis

Commands: `analyze FILE`, `filter FILE [--month YYYY-MM] [--category NAME]`, `export FILE [--out-dir DIR]`. They read the file given on the command line (not `data/transactions.csv`) and never change it.

Sample files: `data/sample_transactions.csv` (24 valid rows) and `data/invalid_transactions.csv` (14 invalid + 2 valid rows).

## Input and schema

**AC17. Load a CSV file into a DataFrame** (TC01)
- Given `data/sample_transactions.csv`
- When the user runs `analyze data/sample_transactions.csv`
- Then the app shows `Loaded data/sample_transactions.csv: 24 valid, 0 invalid row(s).` and the DataFrame has the columns `id, date, kind, category, amount, currency`.

**AC18. Missing file** (TC02)
- When the file does not exist
- Then the app shows `Error: File not found: <path>`, exits with code 1, and shows no Python traceback.

**AC19. Missing columns** (TC04, TC28)
- When a column is missing (e.g. no `currency`), the app shows `Error: Missing columns: currency` and exits with code 1; no analysis runs.
- When the file has no header row, its first row is not used as column names: the app shows `Error: Missing columns: id, date, kind, category, amount, currency`.
- Columns are matched by name, not position: a file with the six columns in another order is accepted.

**AC20. Empty dataset** (TC03, TC23)
- Given a file with only the header row, the app shows `No transactions to analyse.` and exits with code 0.
- Given a file whose rows are all invalid, the app lists them (AC21) and then shows `No valid transactions to analyse.`, without dividing by zero.

## Validation

**AC21. Invalid rows are listed with their line number and reason** (TC05–TC08, TC21, TC22)
- Given `data/invalid_transactions.csv`
- When the user runs `analyze` on it
- Then each invalid row is listed as `Row <line> (<id>): <reason>` (the header is line 1), it is excluded from every total, and the valid rows T101 and T116 are still analysed.

| Row | Value | Reason |
|---|---|---|
| T102 | date `2026-13-40` | `date must be a real date in YYYY-MM-DD format.` |
| T103, T104 | amount `-3.00`, `0` | `amount must be greater than 0.` |
| T105 | amount `abc` | `amount must be a number, e.g. 18.50.` |
| T106, T107 | amount `inf`, `nan` | `amount must be a finite number.` |
| T108 | kind `transfer` | `kind must be income or expense.` |
| T109 | category `gym` | `category must be one of: food, tuition, holiday, shopping, electricity, salary, other.` |
| T110 | currency `GBP` | `currency must be one of: EUR, USD, IDR.` |
| T115 | empty date | `missing value for: date.` (an empty date is never replaced by today) |
| X01, T01a | wrong id format | `id must look like T001.` |

**AC22. Duplicate ids** (TC09)
- Given two rows with id `T120`
- Then both rows are invalid with the reason `duplicate id T120`, neither is counted, and both stay in the file. (The program cannot know which one is correct.)

**AC23. Cleaning, not guessing** (TC24)
- A row with ` EXPENSE `, `Food`, `eur` is valid and stored as `expense`, `food`, `EUR`.
- A misspelled value such as `fod` is rejected, never corrected.

**AC24. The input file is never modified** (TC10)
- After `analyze` and `export` on `data/invalid_transactions.csv`, the file is byte-for-byte identical to before; invalid rows are not deleted.

## Analysis (valid rows only, every amount per currency)

**AC25. Overview** (TC11, TC12)
- Given income 1500.00 EUR and expenses 900.00 + 18.50 EUR
- Then the overview shows EUR: 3 transactions, income 1500.00, expenses 918.50, balance 581.50.
- Given expenses of 18.50 EUR and 250000.00 IDR, the overview has one row per currency and never shows a combined total such as 250018.50.

**AC26. Monthly summary** (TC13, TC27)
- Given EUR income 1500 and expenses 900 in 2026-09, and income 1500 and expenses 400 in 2026-10
- Then the summary has the columns `year_month, currency, income, expenses, balance`, with balance 600.00 for 2026-09 and 1100.00 for 2026-10.
- A month with income but no expenses shows `expenses 0.00`, not a blank or `NaN`.

**AC27. Expense ranking** (TC14)
- Given EUR expenses tuition 900, food 50, shopping 30 and an income in `salary`
- Then the ranking is tuition, food, shopping (highest first), and `salary` is not included.

**AC28. Category percentage with a stated denominator** (TC15, TC19)
- Given EUR expenses tuition 900 and food 100, the shares are 90.00% and 10.00%.
- The output states the denominator: `Denominator: total expenses in the same currency.` and `EUR: total expenses <amount>`.
- The shares of each currency add up to 100% separately (sample file: EUR tuition 1800.00 of 2249.70 = 80.01%).

**AC29. Zero total expenses** (TC16)
- Given a currency with income but no expenses (USD income 1500.00)
- Then the app shows `USD: total expenses 0.00, share N/A`, with no division by zero and no `nan%`.

**AC30. Filter by year-month and/or category** (TC17, TC18, TC25, TC26)
- `filter data/sample_transactions.csv --month 2026-09 --category food` shows T003, T004, T007 and T012, with totals EUR expenses 54.30 and IDR expenses 75000.00.
- `--month 2026-10` alone shows 12 rows; `--category food` alone shows 8 rows.
- A filter with no match shows `No transactions match the filter.` (exit code 0).
- `--month 2026-13` or `--month 2026-9` shows `month must be YYYY-MM, e.g. 2026-09` and exits with code 2.

## Export

**AC31. Export the monthly summary and expense ranking** (TC19)
- When the user runs `export data/sample_transactions.csv --out-dir reports`
- Then `reports/monthly_summary.csv` (`year_month,currency,income,expenses,balance`) and `reports/expense_ranking.csv` (`currency,category,total_expenses,percentage_of_currency_expenses`) are created, with two decimals (e.g. `2026-09,EUR,1700.00,1157.70,542.30` and `EUR,tuition,1800.00,80.01`). The folder is created if needed.
- Reading the files back with `pd.read_csv` gives the same values as the report in memory.

**AC32. Export never overwrites the input file** (TC20)
- When an export file would have the same path as the input file
- Then the app shows `Error: Export would overwrite the input file: <path>`, exits with code 1, and writes nothing.

## Known limitations of Release 2

- **AC33. Release 1 commands are unchanged.** `add`, `undo` and the menu still rewrite `data/transactions.csv` without the invalid rows they skipped, and keep the first row of a duplicated id. This is documented, not fixed; the Release 2 commands only read files.
- No currency conversion: totals and percentages are only compared within one currency.
