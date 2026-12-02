import numpy as np


def calculate_accuracy_metrics(summary_df):
    """Hitung error pengukuran terhadap referensi."""
    reference = summary_df["reference_mass"].to_numpy()
    measured = summary_df["mean_g"].to_numpy()

    error = measured - reference
    absolute_error = np.abs(error)
    relative_error = (absolute_error / reference) * 100

    bias = np.mean(error)
    mae = np.mean(absolute_error)
    rmse = np.sqrt(np.mean(error ** 2))

    result = summary_df.copy()

    result["error_g"] = error
    result["absolute_error_g"] = absolute_error
    result["error_percent"] = relative_error

    return {
        "bias_g": bias,
        "mae_g": mae,
        "rmse_g": rmse,
        "mean_error_percent": np.mean(relative_error),
        "max_error_percent": np.max(relative_error),
        "table": result,
    }