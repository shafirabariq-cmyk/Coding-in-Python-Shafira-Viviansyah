"""Release 2 analysis: summaries of valid transactions with pandas.
Every function takes the valid DataFrame and returns a new DataFrame.
Amounts are always grouped by currency: different currencies are never added."""
import pandas as pd


def overview(df: pd.DataFrame) -> pd.DataFrame:
    """Transactions, income, expenses and balance per currency (TC11, TC12).

    Columns: currency, transactions, income, expenses, balance.
    """
    totals = df.groupby(["currency", "kind"])["amount"].sum().unstack(fill_value=0)
    totals = totals.reindex(columns=["income", "expense"], fill_value=0)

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
        .reindex(columns=["income", "expense"], fill_value=0)
    )
    result = totals.rename(columns={"expense": "expenses"})
    result["balance"] = result["income"] - result["expenses"]
    return result.reset_index().rename_axis(columns=None)