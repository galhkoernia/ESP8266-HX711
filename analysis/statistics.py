import pandas as pd


def calculate_statistics(df):
    """Hitung statistik dasar."""
    values = df["mass_g"]

    return {
        "count": len(values),
        "mean_g": values.mean(),
        "std_g": values.std(),
        "min_g": values.min(),
        "max_g": values.max(),
        "median_g": values.median(),
    }


def calculate_error(df, reference_mass):
    """Hitung error terhadap massa referensi."""
    result = df.copy()

    result["error_g"] = result["mass_g"] - reference_mass
    result["absolute_error_g"] = result["error_g"].abs()
    result["error_percent"] = (
        result["absolute_error_g"] / reference_mass
    ) * 100

    return result


def summarize_error(df):
    """Ringkas hasil error."""
    return {
        "mean_error_g": df["error_g"].mean(),
        "mae_g": df["absolute_error_g"].mean(),
        "max_absolute_error_g": df["absolute_error_g"].max(),
        "mean_error_percent": df["error_percent"].mean(),
        "max_error_percent": df["error_percent"].max(),
    }