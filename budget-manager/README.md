# Personal Budget Manager (Release 1)

A command-line app to record income and expenses, list them, and report balances per currency. Data is saved to a CSV file, and every input is validated at entry.

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11+.

```bash
cd budget-manager
uv sync
```

## Run

```bash
uv run budget-manager
```

Data is stored in `data/transactions.csv` (created on the first save). To start with the sample data instead:

```bash
cp data/sample_transactions.csv data/transactions.csv
uv run budget-manager
```

## Sample data

Two sample files are included in `data/`. Neither is ever modified by the app.

**`data/sample_transactions.csv`**: 24 valid transactions (T001–T024):

- two months: September and October 2026
- income and expenses
- seven categories: salary, tuition, food, shopping, electricity, holiday, other
- three currencies: EUR, IDR, USD (USD appears only in October)

**`data/invalid_transactions.csv`**: 16 rows covering the invalid cases. Each row tests one rule:

| Row id | Problem | Expected reason |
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

The "Expected reason" column describes Release 2. The Release 1 loader still accepts `inf`/`nan` (T106, T107) and keeps the first T120 row.

## Example session

```
=== Budget Manager ===
1. Add transaction
2. List transactions
3. Report
4. Undo last transaction
5. Quit
Choose: 1
Kind (income/expense): expense
Category [food, tuition, holiday, shopping, electricity, salary, other]: gym
Error: category must be one of: food, tuition, holiday, shopping, electricity, salary, other.
Category [food, tuition, holiday, shopping, electricity, salary, other]: Food
Amount: -5
Error: amount must be greater than 0.
Amount: 12.30
Currency [EUR, USD, IDR]: eur
Date (YYYY-MM-DD, Enter = today): 2026-11-24
Saved: T012  2026-11-24  expense  food              12.30 EUR

Choose: 3
Balance per currency:
EUR  income 1500.00 | expense 930.80 | balance 569.20
IDR  income 0.00 | expense 250000.00 | balance -250000.00
USD  income 0.00 | expense 320.00 | balance -320.00

Expenses by category:
EUR  food        30.80
EUR  tuition     900.00
IDR  shopping    250000.00
USD  holiday     320.00
```

## Test

```bash
uv run pytest -v
```

15 tests cover the normal case (adding a valid transaction), boundary cases (amount `0`, `-5`, `0.01`, `abc`; unknown category; invalid dates), reports that never mix currencies, and persistence (save/load round-trip, missing file, invalid rows skipped with row numbers, ids continuing after a reload, undo surviving a reload). Each test is labelled with the acceptance criterion it checks; see `ACCEPTANCE_CRITERIA.md`.

## Project structure

```
budget-manager/
├── README.md, DESIGN.md, AI_DISCLOSURE.md, ACCEPTANCE_CRITERIA.md
├── data/sample_transactions.csv   # 24 valid rows (Sep–Oct 2026, EUR/IDR/USD)
├── data/invalid_transactions.csv  # 14 invalid + 2 valid rows, one case per rule
├── src/budget_manager/
│   ├── models.py       # transaction schema, id generation
│   ├── validation.py   # all input rules and error messages
│   ├── services.py     # add, sort, summarize, undo (no I/O)
│   ├── storage.py      # CSV load/save
│   └── cli.py          # menu, prompts, printing
└── tests/test_budget.py
```

## Known limitations

- No filtering by category, currency or date range.
- No currency conversion: balances are reported separately per currency.
- No export to PDF; data is only stored as CSV.
- Transactions cannot be edited; only the last one can be undone.
- Invalid rows found when loading are reported and skipped. They are not kept, so the next save removes them from `data/transactions.csv`.
- `data/transactions.csv` is read relative to the current folder, so the app must be run from the `budget-manager/` folder.
