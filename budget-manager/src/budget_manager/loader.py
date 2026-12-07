"""Release 2 loader: read a transactions CSV into pandas and check its schema.
Only reads: the input file is never modified."""

from pathlib import Path

import pandas as pd

from budget_manager.models import FIELDS


def read_transactions_csv(path):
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