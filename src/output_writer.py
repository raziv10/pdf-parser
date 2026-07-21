from pathlib import Path
import pandas as pd


def write_csv_if_rows(rows: list, output_path: Path) -> None:
    """
    Write a CSV only if there are rows.
    """
    if not rows:
        print(f"No rows for {output_path.name}. Skipping.")
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output_path, index=False)

    print(f"Output {output_path}")