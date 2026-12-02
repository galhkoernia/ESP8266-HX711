import pandas as pd


def calculate_precision(df):
    """Hitung precision dari pengukuran berulang."""
    values = df["mass_g"]

    mean = values.mean()
    std = values.std()

    if mean == 0:
        cv = 0.0
    else:
        cv = (std / abs(mean)) * 100

    return {
        "count": len(values),
        "mean_g": mean,
        "std_g": std,
        "cv_percent": cv,
    }