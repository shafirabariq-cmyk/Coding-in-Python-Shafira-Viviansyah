"""Release 2 loader: read a transactions CSV into pandas and check its schema.
Only reads: the input file is never modified."""

from pathlib import Path

import pandas as pd

from budget_manager.models import FIELDS
from budget_manager.validation import validate_row


def read_transactions_csv(path: str | Path) -> pd.DataFrame:
    """Read the CSV at `path` as raw text (TC01-TC04).

    Every cell stays a string, so validation sees exactly what is in the file:
    an empty cell stays "" and the text "nan" stays "nan".
    Raises FileNotFoundError or ValueError with a message for the user.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    df = pd.read_csv(path, dtype=str, keep_default_na=False)

    missing = [column for column in FIELDS if column not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    return df


def split_valid_invalid(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate every row of `raw_df` (TC05-TC09, TC21, TC22, TC24).

    Returns (valid_df, invalid_df):
    - valid_df: clean rows, amount as float, date as datetime
    - invalid_df: the original row, its line number in the file and the reason(s)
    Every row sharing a duplicated id is invalid: we cannot know which one is right.
    """
    ids = raw_df["id"].str.strip()
    is_duplicate = ids.duplicated(keep=False) & (ids != "")

    valid_rows, invalid_rows = [], []
    for index, row in raw_df.iterrows():
        reasons = []
        if is_duplicate[index]:
            reasons.append(f"duplicate id {ids[index]}")
        try:
            clean = validate_row(row.to_dict())
        except ValueError as error:
            reasons.append(str(error))

        if reasons:
            invalid_rows.append({"row": index + 2, **row.to_dict(),
                                 "reason": "; ".join(reasons)})
        else:
            valid_rows.append(clean)

    valid_df = pd.DataFrame(valid_rows, columns=FIELDS)
    valid_df["date"] = pd.to_datetime(valid_df["date"])
    invalid_df = pd.DataFrame(invalid_rows, columns=["row", *FIELDS, "reason"])
    return valid_df, invalid_df