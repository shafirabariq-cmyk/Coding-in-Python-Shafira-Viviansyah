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