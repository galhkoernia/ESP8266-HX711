import numpy as np


def calculate_calibration(summary_df):
    """Hitung regresi dan koreksi kalibrasi."""
    x = summary_df["reference_mass"].to_numpy()
    y = summary_df["mean_g"].to_numpy()

    # Regresi: y = slope * x + intercept
    slope, intercept = np.polyfit(x, y, 1)

    # Prediksi dari model
    y_pred = slope * x + intercept

    # Residual terhadap model
    residual = y - y_pred

    # R-squared
    ss_res = np.sum(residual ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)

    if ss_tot == 0:
        r_squared = 0.0
    else:
        r_squared = 1 - (ss_res / ss_tot)

    # Koreksi hasil pengukuran
    corrected = (y - intercept) / slope

    # Error setelah koreksi
    corrected_error = corrected - x
    corrected_absolute_error = np.abs(corrected_error)
    corrected_error_percent = (
        corrected_absolute_error / x
    ) * 100

    result = summary_df.copy()

    result["calibration_prediction_g"] = y_pred
    result["calibration_residual_g"] = residual
    result["corrected_mass_g"] = corrected
    result["corrected_error_g"] = corrected_error
    result["corrected_absolute_error_g"] = corrected_absolute_error
    result["corrected_error_percent"] = corrected_error_percent

    return {
        "slope": slope,
        "intercept": intercept,
        "r_squared": r_squared,
        "bias_corrected_g": np.mean(corrected_error),
        "mae_corrected_g": np.mean(corrected_absolute_error),
        "rmse_corrected_g": np.sqrt(
            np.mean(corrected_error ** 2)
        ),
        "max_corrected_error_g": np.max(
            corrected_absolute_error
        ),
        "mean_corrected_error_percent": np.mean(
            corrected_error_percent
        ),
        "max_corrected_error_percent": np.max(
            corrected_error_percent
        ),
        "table": result,
    }
