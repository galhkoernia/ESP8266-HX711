import argparse
import math
from pathlib import Path

import pandas as pd


DEFAULT_INPUT = (
    Path(__file__).resolve().parent.parent / "data" / "raw_data.csv"
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Inspect and summarize numeric readings in a CSV file."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"Input CSV path (default: {DEFAULT_INPUT})",
    )
    parser.add_argument(
        "--value-column",
        help=(
            "Numeric column to inspect (defaults to raw, then raw_value "
            "or legacy weight_g)."
        ),
    )
    return parser.parse_args()


def main():
    args = parse_args()
    csv_file = args.input.expanduser().resolve()
    if not csv_file.is_file():
        raise SystemExit(f"ERROR: CSV file tidak ditemukan: {csv_file}")

    try:
        df = pd.read_csv(csv_file)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        raise SystemExit(f"ERROR: CSV tidak dapat dibaca: {error}") from error

    value_column = args.value_column
    if value_column is None:
        if "raw" in df.columns:
            value_column = "raw"
        elif "raw_value" in df.columns:
            value_column = "raw_value"
        elif "weight_g" in df.columns:
            value_column = "weight_g"
        else:
            raise SystemExit(
                "ERROR: Kolom 'raw'/'raw_value' tidak ditemukan. "
                "Gunakan --value-column untuk memilih kolom numerik."
            )
    elif value_column not in df.columns:
        raise SystemExit(f"ERROR: Kolom '{value_column}' tidak ditemukan di CSV.")

    original_values = df[value_column]
    numeric_values = pd.to_numeric(original_values, errors="coerce")
    finite_mask = numeric_values.map(
        lambda value: pd.notna(value) and math.isfinite(value)
    )
    values = numeric_values[finite_mask]

    row_count = len(df)
    missing_count = int(original_values.isna().sum())
    valid_count = len(values)
    invalid_count = row_count - missing_count - valid_count

    if values.empty:
        raise SystemExit(
            f"ERROR: Tidak ada data numerik valid pada kolom '{value_column}'."
        )

    print("=" * 55)
    print(" BASIC DATA INSPECTION")
    print("=" * 55)
    print(f"File                   : {csv_file}")
    print(f"Value column           : {value_column}")
    print(f"Rows                   : {row_count}")
    print(f"Valid numeric readings : {valid_count}")
    print(f"Missing readings       : {missing_count}")
    print(f"Invalid readings       : {invalid_count}")
    print()
    print("STATISTICS (reading values; no load category inferred)")
    print("-" * 55)
    print(f"Mean                   : {values.mean():.3f}")
    print(f"Minimum                : {values.min():.3f}")
    print(f"Maximum                : {values.max():.3f}")
    print(f"Sample standard dev.   : {values.std():.3f}")
    print("=" * 55)


if __name__ == "__main__":
    main()
