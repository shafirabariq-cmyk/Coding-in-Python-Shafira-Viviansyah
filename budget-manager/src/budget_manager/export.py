"""Release 2 export: write the reports as CSV files.
The input transaction file is never overwritten."""
from pathlib import Path

import pandas as pd

from budget_manager.analysis import expense_ranking, monthly_summary


def export_reports(df: pd.DataFrame, input_path: str | Path, out_dir: str | Path) -> list[Path]:
    """Write monthly_summary.csv and expense_ranking.csv into `out_dir` (TC19, TC20).

    Refuses before writing anything if an output file would replace the input file.
    The folder is created if needed. Numbers are written with two decimals.
    Returns the paths of the files written.
    """
    out_dir = Path(out_dir)
    reports = {
        "monthly_summary.csv": monthly_summary(df),
        "expense_ranking.csv": expense_ranking(df),
    }
    paths = [out_dir / name for name in reports]

    if Path(input_path).resolve() in [path.resolve() for path in paths]:
        raise ValueError(f"Export would overwrite the input file: {input_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    for path, report in zip(paths, reports.values()):
        report.to_csv(path, index=False, float_format="%.2f")
    return paths