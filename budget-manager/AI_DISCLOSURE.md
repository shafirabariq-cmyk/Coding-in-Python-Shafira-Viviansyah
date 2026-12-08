# AI Disclosure

## Release 2 (pandas analysis)

I acknowledge the use of Claude Code (Anthropic, model Claude Opus 5.5, in VS Code) as a step-by-step tutor for Release 2.

### What Claude generated or modified

- **Code it proposed, which I added to the files myself, ran and debugged:**
  - `src/budget_manager/validation.py`: the `math.isfinite` check in `validate_amount`, and `validate_month`
  - `src/budget_manager/loader.py`: `read_transactions_csv`, `split_valid_invalid`
  - `src/budget_manager/analysis.py`: `overview`, `monthly_summary`, `expense_ranking`, `format_percentage`, `filter_transactions`
  - `src/budget_manager/export.py`: `export_reports`
  - `src/budget_manager/cli.py`: the `analyze`, `filter` and `export` commands and their printing functions
  - `tests/test_analysis.py`: the test code for my test cases
- **Files Claude edited directly:**
  - `data/sample_transactions.csv` and `data/invalid_transactions.csv`: only changed the separator from tabs to commas (the rows are mine)
  - `README.md` and `DESIGN.md`: drafted from my results and decisions; I reviewed and edited them

### Why I used it, and what I did myself

I used Claude to learn pandas through this project one step at a time: for each step I first wrote or reviewed a failing test, then added the code, ran `pytest`, and committed. Things I did myself:

- Wrote the test-case plan (TC01–TC29), including expected results. Claude reviewed it; I then added the missing cases it pointed out and made unclear expected results explicit.
- Created both sample files and calculated their totals by hand before writing code (e.g. EUR expenses 2249.70, tuition 80.01%). Claude re-calculated them, and every number matched.
- Decided the rules: reject every row of a duplicated id, reject a file without a header, keep error messages identical to `validation.py`, and document (not fix) the Release 1 limitation.
- Checked Claude's suggestions against the course syllabus (Sessions 6, 13–14 and 17) before keeping the row-by-row validation with `validate_row`.
- Debugged my own mistakes: files created in `__pycache__/` or the project root instead of `src/budget_manager/`, a missing dot in an import, a deleted `validate_date`, and a test pasted into the wrong file.

## Interpretation

- **Tuition dominates EUR spending.** Tuition is 1800.00 of 2249.70 EUR expenses (80.01%), so every other EUR category together is under 20%. Cutting food or shopping would change the EUR balance far less than tuition does.
- **USD went negative in October.** USD income was 100.00 and expenses 320.00, a balance of -220.00, while IDR stayed positive in both months (2,675,000.00 in September and 2,950,000.00 in October). Each currency has to be read on its own, because a positive IDR balance does not cover a USD deficit without a conversion.

**Limitation:** there is no currency conversion, so the app cannot say whether the month as a whole was positive or negative. Totals are also only as complete as the file: rows with a duplicated id are excluded until the file is corrected.

### Prompts used include (translated from Indonesian)

- "Guide me through the second assignment and do not make direct changes; explain from the objective."
- "Help me make a step-by-step plan for Release 2."
- "Guide me step by step from phase 0."
- "Explain what `@pytest.mark.parametrize` means."
- "If a file has no header, are the values mapped to the columns automatically?"

### Two AI outputs I checked

**1. `inf` and `nan` amounts**

- **Input:** `validate_amount("inf")` and `validate_amount("nan")` (rows T106 and T107)
- **Expected:** `ValueError: amount must be a finite number.`
- **Actual (Release 1 code):** no error. The test failed with `DID NOT RAISE ValueError`, and the Release 1 loader accepted T106 and T107 as valid. Cause: `nan <= 0` is `False`, so the `amount <= 0` check let both through.
- **Correction:** added `if not math.isfinite(value)` before the `> 0` check. The two tests now pass, and `analyze`, `add` and the Release 1 loader all reject the rows.

**2. Zero totals printed as `0` instead of `0.00`**

- **Input:** `uv run budget-manager filter data/sample_transactions.csv --month 2026-09 --category food`
- **Expected:** totals row `EUR 3 0.00 54.30 -54.30`
- **Actual:** `EUR 3 0 54.30 -54.30`. The income column was an integer column because `fill_value=0` filled it with the integer 0, so the two-decimal format did not apply. My test `test_cli_filter_totals_show_two_decimals` failed.
- **Correction:** added `.astype(float)` after `reindex(..., fill_value=0)` in `overview`. A second test (`test_cli_export_month_without_expenses_writes_zero`, TC27) showed that `monthly_summary` needed the same fix, otherwise `monthly_summary.csv` would contain `0` for a month without expenses.


### How the main parts work

**Monthly grouping.** From each date (for example `2026-09-04`) I take only the month (`2026-09`). Then I add up the amounts per month, per currency and per kind (income or expense). Currency is part of the grouping so that EUR, USD and IDR are never added together. If a month has no expenses, it shows `0.00` instead of an empty cell.

**Category percentage.** A category's share is its total divided by all expenses in the same currency. For example, tuition is 1800.00 out of 2249.70 EUR, so 80.01%. I use `transform("sum")` because it puts the currency total next to every category row, so each row can be divided directly; a normal `sum()` would give only one number per currency. If a currency has no expenses, the share shows `N/A`, because dividing by zero is not possible.

**Invalid rows.** Every row is checked with `validate_row()`, the same function the `add` command from Release 1 uses, so both give the same error messages. If an id appears twice, both rows are rejected, because I cannot know which one is correct. The user sees the line number and the reason for each rejected row, and the input file is never changed.

## Release 1

I acknowledge the use of Claude (https://claude.ai, Anthropic) to plan and implement Release 1.

**How I used it**
- To understand the brief and translate my own requirements (category list, rejecting unknown categories, supported currencies EUR/USD/IDR, separate balances per currency, today's date as default) into testable CLI acceptance criteria (`ACCEPTANCE_CRITERIA.md`).
- To set up the project with `uv` and restructure my course repository.
- To generate the code in `src/budget_manager/`, the tests in `tests/test_budget.py`, the sample data, and first drafts of `README.md` and `DESIGN.md`.

**Prompts used include**
- "Can you guide me through this assignment?" (with the Practice 1 brief attached)
- "Could you please complete the AC for Release 1?"
- "I want to use uv init for the folder; guide me from the terminal."
- "Translate the AC into validation.py."
- "Please put everything in first, I have limited time."

**How I used the output**
I defined the business rules myself, then reviewed the generated code, ran the tests and the app on my machine, and edited the documentation. Because of limited time in this session, I used the generated implementation as a reference, and I am going through each module (validation, services, storage, CLI) so that I can explain and modify it myself.
