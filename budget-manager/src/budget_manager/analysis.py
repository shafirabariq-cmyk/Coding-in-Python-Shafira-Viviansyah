"""Release 2 analysis: summaries of valid transactions with pandas.
Every function takes the valid DataFrame and returns a new DataFrame.
Amounts are always grouped by currency: different currencies are never added."""
import pandas as pd


def overview(df: pd.DataFrame) -> pd.DataFrame:
    """Transactions, income, expenses and balance per currency (TC11, TC12).

    Columns: currency, transactions, income, expenses, balance.
    """
    totals = df.groupby(["currency", "kind"])["amount"].sum().unstack(fill_value=0)
    totals = totals.reindex(columns=["income", "expense"], fill_value=0).astype(float)

    result = pd.DataFrame({
        "transactions": df.groupby("currency").size(),
        "income": totals["income"],
        "expenses": totals["expense"],
    })
    result["balance"] = result["income"] - result["expenses"]
    return result.reset_index()


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Income, expenses and balance per year-month and currency (TC13, TC27).

    Columns: year_month, currency, income, expenses, balance.
    A month with no expenses shows 0, not a blank.
    """
    with_month = df.assign(year_month=df["date"].dt.strftime("%Y-%m"))
    totals = (
        with_month.groupby(["year_month", "currency", "kind"])["amount"].sum()
        .unstack(fill_value=0)
        .reindex(columns=["income", "expense"], fill_value=0).astype(float)
    )
    result = totals.rename(columns={"expense": "expenses"})
    result["balance"] = result["income"] - result["expenses"]
    return result.reset_index().rename_axis(columns=None)


def expense_ranking(df: pd.DataFrame) -> pd.DataFrame:
    """Total expenses per category, highest first, with each category's share (TC14, TC15).

    Columns: currency, category, total_expenses, percentage_of_currency_expenses.
    Denominator of the percentage: total expenses in the SAME currency.
    The percentage is NaN (shown as N/A) if that denominator is zero.
    """
    expenses = df[df["kind"] == "expense"]
    ranking = (
        expenses.groupby(["currency", "category"])["amount"].sum()
        .rename("total_expenses")
        .reset_index()
    )
    currency_total = ranking.groupby("currency")["total_expenses"].transform("sum")
    ranking["percentage_of_currency_expenses"] = (
        ranking["total_expenses"] / currency_total * 100
    ).where(currency_total > 0)
    return ranking.sort_values(
        ["currency", "total_expenses"], ascending=[True, False], ignore_index=True
    )


def format_percentage(value: float) -> str:
    """Show a percentage for people: 80.010668 -> '80.01%'; NaN -> 'N/A' (TC16).

    NaN means the denominator (total expenses in that currency) was zero.
    """
    if pd.isna(value):
        return "N/A"
    return f"{value:.2f}%"


def filter_transactions(
    df: pd.DataFrame, month: str | None = None, category: str | None = None
) -> pd.DataFrame:
    """Rows matching a year-month and/or a category (TC17, TC18, TC25).

    `month` is 'YYYY-MM' and `category` is lowercase: both are checked by
    validation.py before they get here. None means "do not filter on this".
    """
    mask = pd.Series(True, index=df.index)
    if month is not None:
        mask &= df["date"].dt.strftime("%Y-%m") == month
    if category is not None:
        mask &= df["category"] == category
    return df[mask].reset_index(drop=True)