"""Release 2 tests: pandas loader, analysis, filters and export.
Each test names the test case (TCxx) it checks."""

from pathlib import Path
import pytest

from budget_manager.loader import read_transactions_csv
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
