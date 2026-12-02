def calculate_repeatability(df):
    """Hitung variasi pengukuran berulang."""
    values = df["mass_g"]

    mean = values.mean()
    std = values.std()

    if mean == 0:
        cv = 0.0
    else:
        cv = (std / abs(mean)) * 100

    return {
        "repeatability_mean_g": mean,
        "repeatability_std_g": std,
        "repeatability_cv_percent": cv,
    }