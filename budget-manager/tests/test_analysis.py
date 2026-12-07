"""Release 2 tests: pandas loader, analysis, filters and export.
Each test names the test case (TCxx) it checks."""

import pytest

from budget_manager.validation import validate_amount, validate_month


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