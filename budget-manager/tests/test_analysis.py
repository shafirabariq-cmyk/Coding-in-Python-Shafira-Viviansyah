"""Release 2 tests: pandas loader, analysis, filters and export.
Each test names the test case (TCxx) it checks."""

from pathlib import Path
import pandas as pd   
import pytest

from budget_manager.analysis import (
    expense_ranking,
    filter_transactions,
    format_percentage,
    monthly_summary,
    overview,
)
from budget_manager.cli import run
from budget_manager.export import export_reports
from budget_manager.loader import read_transactions_csv, split_valid_invalid
from budget_manager.validation import validate_amount, validate_month

DATA_DIR = Path(__file__).parent.parent / "data"
HEADER = "id,date,kind,category,amount,currency\n"

# TC07: non-numeric, inf and nan amounts 
@pytest.mark.parametrize("text", ["inf", "nan"])
def test_amount_inf_or_nan_is_rejected(text):  # TC07: T106, T107
    with pytest.raises(ValueError, match="amount must be a finite number."):
        validate_amount(text)


def test_amount_text_is_rejected():  # TC07: T105
    with pytest.raises(ValueError, match="amount must be a number, e.g. 18.50."):
        validate_amount("abc")

# TC26: --month must be YYYY-MM
@pytest.mark.parametrize("text, expected", [
    ("2026-09", "2026-09"),
    (" 2026-09 ", "2026-09"),
])


def test_valid_month_is_accepted(text, expected):  # TC26
    assert validate_month(text) == expected


@pytest.mark.parametrize("text", ["2026-9", "2026-13", "2026-00", "abc", ""])
def test_invalid_month_is_rejected(text):  # TC26
    with pytest.raises(ValueError, match="month must be YYYY-MM"):
        validate_month(text)


# Loader part A: file and schema checks
def test_sample_file_loads_with_all_columns():  # TC01
    df = read_transactions_csv(DATA_DIR / "sample_transactions.csv")
    assert list(df.columns) == ["id", "date", "kind", "category", "amount", "currency"]
    assert len(df) == 24


def test_missing_file_gives_clear_message(tmp_path):  # TC02
    with pytest.raises(FileNotFoundError, match="File not found"):
        read_transactions_csv(tmp_path / "does_not_exist.csv")


def test_missing_column_is_named(tmp_path):  # TC04
    path = tmp_path / "missing_col.csv"
    path.write_text("id,date,kind,category,amount\nT001,2026-09-01,income,salary,100\n")
    with pytest.raises(ValueError, match="Missing columns: currency"):
        read_transactions_csv(path)


def test_header_only_file_gives_empty_dataframe(tmp_path):  # TC03
    path = tmp_path / "empty.csv"
    path.write_text(HEADER)
    df = read_transactions_csv(path)
    assert len(df) == 0


def test_file_without_header_is_rejected(tmp_path):  # TC28
    path = tmp_path / "no_header.csv"
    path.write_text("T001,2026-09-01,income,salary,1500.00,EUR\n")
    with pytest.raises(ValueError, match="Missing columns: id, date, kind, category, amount, currency"):
        read_transactions_csv(path)


# Loader part B: row validation on data/invalid_transactions.csv
INVALID_FILE = DATA_DIR / "invalid_transactions.csv"


def load_invalid_sample():
    """Helper: split the invalid sample file into (valid_df, invalid_df)."""
    return split_valid_invalid(read_transactions_csv(INVALID_FILE))


def test_invalid_file_keeps_only_valid_rows():  # TC05 (required invalid-data test)
    valid_df, invalid_df = load_invalid_sample()
    assert list(valid_df["id"]) == ["T101", "T116"]
    assert len(invalid_df) == 14


@pytest.mark.parametrize("tx_id, expected_reason", [
    ("T102", "date must be a real date in YYYY-MM-DD format."),   # TC05
    ("T103", "amount must be greater than 0."),                   # TC06
    ("T104", "amount must be greater than 0."),                   # TC06
    ("T105", "amount must be a number, e.g. 18.50."),             # TC07
    ("T106", "amount must be a finite number."),                  # TC07
    ("T107", "amount must be a finite number."),                  # TC07
    ("T108", "kind must be income or expense."),                  # TC08
    ("T109", "category must be one of: food, tuition, holiday, "
             "shopping, electricity, salary, other."),            # TC08
    ("T110", "currency must be one of: EUR, USD, IDR."),          # TC08
    ("T115", "missing value for: date."),                         # TC21
    ("X01", "id must look like T001."),                           # TC22
    ("T01a", "id must look like T001."),                          # TC22
])
def test_each_invalid_row_has_its_reason(tx_id, expected_reason):
    _, invalid_df = load_invalid_sample()
    reasons = invalid_df.loc[invalid_df["id"] == tx_id, "reason"].tolist()
    assert reasons == [expected_reason]


def test_invalid_row_reports_file_line_number():  # TC05: header is line 1
    _, invalid_df = load_invalid_sample()
    assert invalid_df.loc[invalid_df["id"] == "T102", "row"].tolist() == [3]


def test_all_rows_with_a_duplicated_id_are_rejected():  # TC09
    valid_df, invalid_df = load_invalid_sample()
    reasons = invalid_df.loc[invalid_df["id"] == "T120", "reason"].tolist()
    assert reasons == ["duplicate id T120", "duplicate id T120"]
    assert "T120" not in list(valid_df["id"])


def test_case_and_spaces_are_normalised():  # TC24
    valid_df, _ = load_invalid_sample()
    row = valid_df[valid_df["id"] == "T116"].iloc[0]
    assert (row["kind"], row["category"], row["currency"]) == ("expense", "food", "EUR")


def test_loading_never_changes_the_file():  # TC10
    before = INVALID_FILE.read_bytes()
    load_invalid_sample()
    assert INVALID_FILE.read_bytes() == before


# Analysis: overview per currency
def make_valid_df(tmp_path, rows):
    """Helper: write CSV rows under the header and return the valid DataFrame."""
    path = tmp_path / "transactions.csv"
    path.write_text(HEADER + rows)
    valid_df, _ = split_valid_invalid(read_transactions_csv(path))
    return valid_df


def test_overview_totals(tmp_path):  # TC11 (required normal-summary test)
    df = make_valid_df(tmp_path,
                       "T001,2026-09-01,income,salary,1500.00,EUR\n"
                       "T002,2026-09-02,expense,tuition,900.00,EUR\n"
                       "T003,2026-09-04,expense,food,18.50,EUR\n")
    result = overview(df)
    assert len(result) == 1
    eur = result.iloc[0]
    assert eur["currency"] == "EUR"
    assert eur["transactions"] == 3
    assert eur["income"] == pytest.approx(1500.00)
    assert eur["expenses"] == pytest.approx(918.50)
    assert eur["balance"] == pytest.approx(581.50)


def test_overview_never_adds_currencies_together(tmp_path):  # TC12
    df = make_valid_df(tmp_path,
                       "T001,2026-09-04,expense,food,18.50,EUR\n"
                       "T002,2026-09-05,expense,shopping,250000.00,IDR\n")
    result = overview(df).set_index("currency")
    assert list(result.index) == ["EUR", "IDR"]
    assert result.loc["EUR", "expenses"] == pytest.approx(18.50)
    assert result.loc["IDR", "expenses"] == pytest.approx(250000.00)


def test_overview_of_sample_file():  # TC01 sample, numbers checked by hand
    valid_df, _ = split_valid_invalid(read_transactions_csv(DATA_DIR / "sample_transactions.csv"))
    result = overview(valid_df).set_index("currency")
    assert result.loc["EUR", "transactions"] == 17
    assert result.loc["EUR", "balance"] == pytest.approx(950.30)
    assert result.loc["USD", "balance"] == pytest.approx(-220.00)


def test_overview_of_empty_data_has_no_rows(tmp_path):  # TC03 boundary
    df = make_valid_df(tmp_path, "")
    result = overview(df)
    assert len(result) == 0
    assert list(result.columns) == ["currency", "transactions", "income", "expenses", "balance"]


# Analysis: monthly summary per year-month and currency
def test_monthly_summary_two_months(tmp_path):  # TC13
    df = make_valid_df(tmp_path,
                       "T001,2026-09-01,income,salary,1500.00,EUR\n"
                       "T002,2026-09-02,expense,tuition,900.00,EUR\n"
                       "T003,2026-10-01,income,salary,1500.00,EUR\n"
                       "T004,2026-10-02,expense,tuition,400.00,EUR\n")
    result = monthly_summary(df)
    assert list(result.columns) == ["year_month", "currency", "income", "expenses", "balance"]
    assert list(result["year_month"]) == ["2026-09", "2026-10"]
    assert list(result["expenses"]) == pytest.approx([900.00, 400.00])
    assert list(result["balance"]) == pytest.approx([600.00, 1100.00])


def test_month_with_only_income_shows_zero_expenses(tmp_path):  # TC27 boundary
    df = make_valid_df(tmp_path, "T001,2026-11-01,income,salary,1500.00,EUR\n")
    row = monthly_summary(df).iloc[0]
    assert row["year_month"] == "2026-11"
    assert row["expenses"] == 0
    assert row["balance"] == pytest.approx(1500.00)


def test_monthly_summary_of_sample_file():  # TC19 numbers, checked by hand
    valid_df, _ = split_valid_invalid(read_transactions_csv(DATA_DIR / "sample_transactions.csv"))
    result = monthly_summary(valid_df)
    assert len(result) == 5
    first = result.iloc[0]
    assert (first["year_month"], first["currency"]) == ("2026-09", "EUR")
    assert first["income"] == pytest.approx(1700.00)
    assert first["expenses"] == pytest.approx(1157.70)
    assert first["balance"] == pytest.approx(542.30)


# Analysis: expense ranking and category percentage
def test_expense_ranking_sorted_high_to_low(tmp_path):  # TC14
    df = make_valid_df(tmp_path,
                       "T001,2026-09-01,income,salary,1500.00,EUR\n"
                       "T002,2026-09-02,expense,food,50.00,EUR\n"
                       "T003,2026-09-03,expense,tuition,900.00,EUR\n"
                       "T004,2026-09-04,expense,shopping,30.00,EUR\n")
    result = expense_ranking(df)
    assert list(result["category"]) == ["tuition", "food", "shopping"]
    assert list(result["total_expenses"]) == pytest.approx([900.00, 50.00, 30.00])
    assert "salary" not in list(result["category"])


def test_category_percentage_uses_currency_total(tmp_path):  # TC15
    df = make_valid_df(tmp_path,
                       "T001,2026-09-02,expense,tuition,900.00,EUR\n"
                       "T002,2026-09-03,expense,food,100.00,EUR\n")
    result = expense_ranking(df)
    assert list(result["percentage_of_currency_expenses"]) == pytest.approx([90.0, 10.0])
    assert result["percentage_of_currency_expenses"].sum() == pytest.approx(100.0)


def test_expense_ranking_of_sample_file():  # TC19 numbers, checked by hand
    valid_df, _ = split_valid_invalid(read_transactions_csv(DATA_DIR / "sample_transactions.csv"))
    result = expense_ranking(valid_df)
    assert len(result) == 9
    first = result.iloc[0]
    assert (first["currency"], first["category"]) == ("EUR", "tuition")
    assert first["total_expenses"] == pytest.approx(1800.00)
    assert first["percentage_of_currency_expenses"] == pytest.approx(80.01, abs=0.01)
    shares = result.groupby("currency")["percentage_of_currency_expenses"].sum()
    assert list(shares) == pytest.approx([100.0, 100.0, 100.0])


# Analysis: N/A when a currency has no expenses
def test_percentage_is_shown_with_two_decimals():  # TC15, TC19 display
    assert format_percentage(80.010668) == "80.01%"
    assert format_percentage(90.0) == "90.00%"


def test_missing_percentage_is_shown_as_na():  # TC16 boundary
    assert format_percentage(float("nan")) == "N/A"


def test_currency_with_only_income_has_zero_denominator(tmp_path):  # TC16 boundary
    df = make_valid_df(tmp_path,
                       "T001,2026-09-01,income,salary,1500.00,USD\n"
                       "T002,2026-09-02,expense,food,40.00,EUR\n")
    totals = overview(df).set_index("currency")
    assert totals.loc["USD", "expenses"] == 0
    ranking = expense_ranking(df)
    assert list(ranking["currency"]) == ["EUR"]
    assert ranking["percentage_of_currency_expenses"].tolist() == pytest.approx([100.0])


# Analysis: filtered view by year-month and/or category
def load_valid_sample():
    """Helper: the 24 valid transactions of data/sample_transactions.csv."""
    valid_df, _ = split_valid_invalid(read_transactions_csv(DATA_DIR / "sample_transactions.csv"))
    return valid_df


def test_filter_by_month_and_category():  # TC17 (required filter test)
    result = filter_transactions(load_valid_sample(), month="2026-09", category="food")
    assert list(result["id"]) == ["T003", "T004", "T007", "T012"]
    totals = overview(result).set_index("currency")
    assert totals.loc["EUR", "expenses"] == pytest.approx(54.30)
    assert totals.loc["IDR", "expenses"] == pytest.approx(75000.00)


def test_filter_by_month_only():  # TC25a
    result = filter_transactions(load_valid_sample(), month="2026-10")
    assert len(result) == 12
    assert list(result["id"]) == [f"T{n:03d}" for n in range(13, 25)]
    totals = overview(result).set_index("currency")
    assert totals.loc["EUR", "income"] == pytest.approx(1500.00)
    assert totals.loc["EUR", "expenses"] == pytest.approx(1092.00)
    assert totals.loc["USD", "expenses"] == pytest.approx(320.00)


def test_filter_by_category_only():  # TC25b
    result = filter_transactions(load_valid_sample(), category="food")
    assert len(result) == 8
    totals = overview(result).set_index("currency")
    assert totals.loc["EUR", "expenses"] == pytest.approx(130.20)
    assert totals.loc["IDR", "expenses"] == pytest.approx(125000.00)


def test_filter_with_no_match_is_empty_not_an_error():  # TC18 boundary
    result = filter_transactions(load_valid_sample(), month="2027-01")
    assert len(result) == 0
    assert list(result.columns) == ["id", "date", "kind", "category", "amount", "currency"]


def test_no_filter_returns_everything():  # TC25 boundary
    assert len(filter_transactions(load_valid_sample())) == 24


# Export: monthly summary and expense ranking as CSV files
def test_export_then_read_back(tmp_path):  # TC19 (required export/read-back test)
    valid_df = load_valid_sample()
    out_dir = tmp_path / "reports"  # does not exist yet: export must create it
    paths = export_reports(valid_df, DATA_DIR / "sample_transactions.csv", out_dir)
    assert [path.name for path in paths] == ["monthly_summary.csv", "expense_ranking.csv"]

    monthly = pd.read_csv(out_dir / "monthly_summary.csv")
    assert list(monthly.columns) == ["year_month", "currency", "income", "expenses", "balance"]
    assert len(monthly) == 5
    assert list(monthly["balance"]) == pytest.approx(list(monthly_summary(valid_df)["balance"]))
    first_line = (out_dir / "monthly_summary.csv").read_text().splitlines()[1]
    assert first_line == "2026-09,EUR,1700.00,1157.70,542.30"

    ranking = pd.read_csv(out_dir / "expense_ranking.csv")
    assert list(ranking.columns) == ["currency", "category",
                                     "total_expenses", "percentage_of_currency_expenses"]
    assert len(ranking) == 9
    expected_shares = list(expense_ranking(valid_df)["percentage_of_currency_expenses"])
    assert list(ranking["percentage_of_currency_expenses"]) == pytest.approx(expected_shares, abs=0.01)


def test_export_refuses_to_overwrite_the_input(tmp_path):  # TC20
    input_path = tmp_path / "monthly_summary.csv"
    input_path.write_text(HEADER + "T001,2026-09-01,income,salary,1500.00,EUR\n")
    before = input_path.read_bytes()
    valid_df, _ = split_valid_invalid(read_transactions_csv(input_path))

    with pytest.raises(ValueError, match="Export would overwrite the input file"):
        export_reports(valid_df, input_path, tmp_path)
    assert input_path.read_bytes() == before
    assert not (tmp_path / "expense_ranking.csv").exists()


def test_export_never_changes_the_original_file(tmp_path):  # TC10
    before = INVALID_FILE.read_bytes()
    valid_df, _ = load_invalid_sample()
    export_reports(valid_df, INVALID_FILE, tmp_path / "reports")
    assert INVALID_FILE.read_bytes() == before


# CLI: loading, error messages and exit codes
SAMPLE_FILE = str(DATA_DIR / "sample_transactions.csv")


def test_cli_missing_file_exits_with_clear_message(capsys):  # TC02
    with pytest.raises(SystemExit) as exit_info:
        run(["analyze", "data/does_not_exist.csv"])
    assert exit_info.value.code == 1
    assert "Error: File not found: data/does_not_exist.csv" in capsys.readouterr().err


def test_cli_missing_column_exits_with_clear_message(tmp_path, capsys):  # TC04
    path = tmp_path / "missing_col.csv"
    path.write_text("id,date,kind,category,amount\nT001,2026-09-01,income,salary,100\n")
    with pytest.raises(SystemExit) as exit_info:
        run(["analyze", str(path)])
    assert exit_info.value.code == 1
    assert "Error: Missing columns: currency" in capsys.readouterr().err


def test_cli_header_only_file(tmp_path, capsys):  # TC03
    path = tmp_path / "empty.csv"
    path.write_text(HEADER)
    run(["analyze", str(path)])
    assert "No transactions to analyse." in capsys.readouterr().out


def test_cli_all_rows_invalid(tmp_path, capsys):  # TC23
    path = tmp_path / "all_invalid.csv"
    path.write_text(HEADER
                    + "T102,2026-13-40,expense,food,10.00,EUR\n"
                    + "T103,2026-09-05,expense,food,-3.00,EUR\n")
    run(["analyze", str(path)])
    out = capsys.readouterr().out
    assert "Row 2 (T102): date must be a real date in YYYY-MM-DD format." in out
    assert "Row 3 (T103): amount must be greater than 0." in out
    assert "No valid transactions to analyse." in out


# CLI: analyze output
def test_cli_analyze_sample_file(capsys):  # TC01
    run(["analyze", SAMPLE_FILE])
    out = capsys.readouterr().out
    assert "24 valid, 0 invalid row(s)" in out
    assert "Denominator: total expenses in the same currency." in out
    assert "EUR: total expenses 2249.70" in out
    assert "80.01%" in out                      # tuition share of EUR expenses
    assert "IDR: total expenses 375000.00" in out
    assert "-220.00" in out                     # USD balance in October


def test_cli_shows_na_for_currency_without_expenses(tmp_path, capsys):  # TC16
    path = tmp_path / "income_only_usd.csv"
    path.write_text(HEADER
                    + "T001,2026-09-01,income,salary,1500.00,USD\n"
                    + "T002,2026-09-02,expense,food,40.00,EUR\n")
    run(["analyze", str(path)])
    out = capsys.readouterr().out
    assert "USD: total expenses 0.00, share N/A" in out
    assert "EUR: total expenses 40.00" in out
    assert "nan" not in out.lower()


def test_cli_analyze_invalid_sample_lists_reasons(capsys):  # TC05 via CLI
    run(["analyze", str(INVALID_FILE)])
    out = capsys.readouterr().out
    assert "2 valid, 14 invalid row(s)" in out
    assert "Row 3 (T102): date must be a real date in YYYY-MM-DD format." in out
    assert "Row 12 (T120): duplicate id T120" in out
    assert "Row 13 (T120): duplicate id T120" in out


# CLI: filter output
def test_cli_filter_by_month_and_category(capsys):  # TC17
    run(["filter", SAMPLE_FILE, "--month", "2026-09", "--category", "Food"])
    out = capsys.readouterr().out
    assert "4 transaction(s) match the filter" in out
    for tx_id in ["T003", "T004", "T007", "T012"]:
        assert tx_id in out
    assert "T001" not in out
    assert "54.30" in out
    assert "75000.00" in out


def test_cli_filter_totals_show_two_decimals(capsys):  # TC17 display
    run(["filter", SAMPLE_FILE, "--month", "2026-09", "--category", "food"])
    out = capsys.readouterr().out
    eur_line = next(line for line in out.splitlines() if line.strip().startswith("EUR"))
    assert eur_line.split() == ["EUR", "3", "0.00", "54.30", "-54.30"]


def test_cli_filter_with_no_match(capsys):  # TC18
    run(["filter", SAMPLE_FILE, "--month", "2027-01"])
    assert "No transactions match the filter." in capsys.readouterr().out


@pytest.mark.parametrize("month", ["2026-13", "2026-9"])
def test_cli_filter_rejects_bad_month(month, capsys):  # TC26
    with pytest.raises(SystemExit) as exit_info:
        run(["filter", SAMPLE_FILE, "--month", month])
    assert exit_info.value.code == 2
    assert "month must be YYYY-MM, e.g. 2026-09" in capsys.readouterr().err


def test_cli_filter_rejects_unknown_category(capsys):  # TC08 rule, filter side
    with pytest.raises(SystemExit) as exit_info:
        run(["filter", SAMPLE_FILE, "--category", "fod"])
    assert exit_info.value.code == 2
    assert "category must be one of" in capsys.readouterr().err


# CLI: export command
def test_cli_export_writes_both_reports(tmp_path, capsys):  # TC19 via CLI
    out_dir = tmp_path / "reports"
    run(["export", SAMPLE_FILE, "--out-dir", str(out_dir)])
    out = capsys.readouterr().out
    assert f"Saved: {out_dir / 'monthly_summary.csv'}" in out
    assert f"Saved: {out_dir / 'expense_ranking.csv'}" in out
    ranking_lines = (out_dir / "expense_ranking.csv").read_text().splitlines()
    assert ranking_lines[1] == "EUR,tuition,1800.00,80.01"


def test_cli_export_month_without_expenses_writes_zero(tmp_path):  # TC27 in the exported file
    path = tmp_path / "income_only_month.csv"
    path.write_text(HEADER + "T001,2026-11-01,income,salary,1500.00,EUR\n")
    run(["export", str(path), "--out-dir", str(tmp_path / "reports")])
    monthly_lines = (tmp_path / "reports" / "monthly_summary.csv").read_text().splitlines()
    assert monthly_lines[1] == "2026-11,EUR,1500.00,0.00,1500.00"


def test_cli_export_refuses_to_overwrite_input(tmp_path, capsys):  # TC20 via CLI
    input_path = tmp_path / "monthly_summary.csv"
    input_path.write_text(HEADER + "T001,2026-09-01,income,salary,1500.00,EUR\n")
    before = input_path.read_bytes()
    with pytest.raises(SystemExit) as exit_info:
        run(["export", str(input_path), "--out-dir", str(tmp_path)])
    assert exit_info.value.code == 1
    assert "Error: Export would overwrite the input file" in capsys.readouterr().err
    assert input_path.read_bytes() == before