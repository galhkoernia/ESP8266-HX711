import pandas as pd


def check_columns(df, required_columns):
    """Cek kolom yang dibutuhkan."""
    missing = [col for col in required_columns if col not in df.columns]

    if missing:
        raise ValueError(f"Kolom tidak ditemukan: {missing}")


def clean_numeric_columns(df):
    """Pastikan kolom pengukuran bertipe angka."""
    numeric_columns = [
        "adc_counts",
        "mass_g",
        "spread_counts",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    return df


def remove_invalid_rows(df):
    """Buang baris yang tidak punya data pengukuran."""
    before = len(df)

    df = df.dropna(
        subset=[
            "adc_counts",
            "mass_g",
            "spread_counts",
        ]
    ).copy()

    removed = before - len(df)

    return df, removed


def detect_outliers_iqr(df, column="mass_g"):
    """Tandai nilai yang berada di luar batas IQR."""
    q1 = df[column].quantile(0.25)
    q3 = df[column].quantile(0.75)

    iqr = q3 - q1

    lower_limit = q1 - 1.5 * iqr
    upper_limit = q3 + 1.5 * iqr

    df["is_outlier"] = (
        (df[column] < lower_limit)
        | (df[column] > upper_limit)
    )

    limits = {
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "lower_limit": lower_limit,
        "upper_limit": upper_limit,
    }

    return df, limits