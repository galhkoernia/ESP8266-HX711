from pathlib import Path

import pandas as pd


# Sesuaikan dengan massa referensi aktual pada eksperimen.
REFERENCE_WEIGHT = 100.0
CSV_FILE = Path(__file__).resolve().parent.parent / "data" / "load_cell_data.csv"


def main():
    if not CSV_FILE.is_file():
        raise SystemExit(f"ERROR: CSV file tidak ditemukan: {CSV_FILE}")

    try:
        df = pd.read_csv(CSV_FILE)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        raise SystemExit(f"ERROR: CSV tidak dapat dibaca: {error}") from error

    if "weight_g" not in df.columns:
        raise SystemExit("ERROR: Kolom 'weight_g' tidak ditemukan di CSV.")

    raw_count = len(df)
    df["weight_g"] = pd.to_numeric(df["weight_g"], errors="coerce")
    df = df.dropna(subset=["weight_g"]).copy()

    if df.empty:
        raise SystemExit("ERROR: Tidak ada data weight_g numerik untuk dianalisis.")

    mean_weight = df["weight_g"].mean()
    minimum = df["weight_g"].min()
    maximum = df["weight_g"].max()
    standard_deviation = df["weight_g"].std()
    negative_count = (df["weight_g"] < 0).sum()
    negative_percentage = (negative_count / len(df)) * 100

    absolute_error = abs(mean_weight - REFERENCE_WEIGHT)
    relative_error = (absolute_error / REFERENCE_WEIGHT) * 100

    print("=" * 55)
    print(" LOAD CELL DATA ANALYSIS")
    print("=" * 55)
    print(f"File: {CSV_FILE}")
    print()
    print("REFERENCE WEIGHT")
    print("-" * 55)
    print(f"Reference weight       : {REFERENCE_WEIGHT:.2f} g")
    print()
    print("DATA")
    print("-" * 55)
    print(f"Raw data               : {raw_count}")
    print(f"Valid data             : {len(df)}")
    print(f"Negative data          : {negative_count}")
    print(f"Negative percentage    : {negative_percentage:.2f} %")
    print()
    print("STATISTICS")
    print("-" * 55)
    print(f"Mean                   : {mean_weight:.2f} g")
    print(f"Minimum                : {minimum:.2f} g")
    print(f"Maximum                : {maximum:.2f} g")
    print(f"Standard deviation     : {standard_deviation:.2f} g")
    print()
    print("ERROR")
    print("-" * 55)
    print(f"Reference weight       : {REFERENCE_WEIGHT:.2f} g")
    print(f"Mean measurement       : {mean_weight:.2f} g")
    print(f"Absolute error         : {absolute_error:.2f} g")
    print(f"Relative error         : {relative_error:.2f} %")
    print("=" * 55)


if __name__ == "__main__":
    main()
