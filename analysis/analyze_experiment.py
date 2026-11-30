from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"

LOADS = [1, 2, 3, 4, 5]


def load_data(load_kg):
    file_path = DATA_DIR / f"{load_kg}kg" / "load_cell_data.csv"

    if not file_path.exists():
        raise FileNotFoundError(
            f"Data {load_kg} kg tidak ditemukan: {file_path}"
        )

    df = pd.read_csv(file_path, skip_blank_lines=False)
    raw_samples = len(df)

    required_columns = ["timestamp_ms", "weight_g"]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Kolom '{column}' tidak ditemukan pada {file_path}"
            )

    df["timestamp_ms"] = pd.to_numeric(
        df["timestamp_ms"], errors="coerce"
    )
    df["weight_g"] = pd.to_numeric(
        df["weight_g"], errors="coerce"
    )

    valid_rows = (
        df["timestamp_ms"].notna()
        & df["weight_g"].notna()
        & np.isfinite(df["timestamp_ms"])
        & np.isfinite(df["weight_g"])
    )
    df = (
        df.loc[valid_rows]
        .sort_values("timestamp_ms")
        .reset_index(drop=True)
    )

    if df.empty:
        raise ValueError(
            f"Tidak ada data valid pada {file_path}"
        )

    # Waktu dimulai dari 0 detik
    df["time_s"] = (
        df["timestamp_ms"] - df["timestamp_ms"].iloc[0]
    ) / 1000

    return df, raw_samples


def analyze_data(df, reference_kg, raw_samples):
    reference_g = reference_kg * 1000

    weight = df["weight_g"]

    interval_s = df["timestamp_ms"].diff().dropna() / 1000
    mean_interval_s = interval_s.mean()

    df["reference_g"] = reference_g
    df["error_g"] = weight - reference_g
    df["absolute_error_g"] = df["error_g"].abs()

    df["relative_error_percent"] = (
        df["absolute_error_g"] / reference_g
    ) * 100

    result = {
        "reference_kg": reference_kg,
        "reference_g": reference_g,

        "raw_samples": raw_samples,
        "samples": len(df),
        "valid_samples": len(df),
        "duration_s": df["time_s"].iloc[-1],

        "mean_interval_s": mean_interval_s,
        "sampling_frequency_hz": (
            1 / mean_interval_s
            if mean_interval_s > 0
            else np.nan
        ),

        "mean_g": weight.mean(),
        "median_g": weight.median(),
        "min_g": weight.min(),
        "max_g": weight.max(),
        "range_g": weight.max() - weight.min(),

        "std_g": weight.std(),
        "cv_percent": (
            weight.std() / abs(weight.mean()) * 100
            if weight.mean() != 0
            else np.nan
        ),

        "negative_count": (weight < 0).sum(),
        "negative_percent": (weight < 0).mean() * 100,

        "mean_error_g": df["error_g"].mean(),
        "mean_absolute_error_g": (
            df["absolute_error_g"].mean()
        ),
        "max_absolute_error_g": (
            df["absolute_error_g"].max()
        ),

        "mean_relative_error_percent": (
            df["relative_error_percent"].mean()
        ),
        "max_relative_error_percent": (
            df["relative_error_percent"].max()
        ),
    }

    return df, result


def save_load_results(df, result, load_kg):
    output_dir = RESULTS_DIR / f"{load_kg}kg"
    plot_dir = output_dir / "plots"

    plot_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Simpan data hasil olahan, bukan data mentah
    df.to_csv(
        output_dir / "processed_data.csv",
        index=False
    )

    pd.DataFrame([result]).to_csv(
        output_dir / "statistics.csv",
        index=False
    )

    # 1. Pembacaan terhadap waktu
    plt.figure(figsize=(10, 5))

    plt.plot(
        df["time_s"],
        df["weight_g"],
        linewidth=1
    )

    plt.axhline(
        result["reference_g"],
        linestyle="--",
        label=f"Reference {result['reference_g']:.0f} g"
    )

    plt.xlabel("Time (s)")
    plt.ylabel("Weight (g)")
    plt.title(f"Load Cell Measurement - {load_kg} kg")
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        plot_dir / "weight_vs_time.png",
        dpi=160
    )

    plt.close()

    # 2. Distribusi pembacaan
    plt.figure(figsize=(8, 5))

    plt.hist(
        df["weight_g"],
        bins="auto"
    )

    plt.axvline(
        result["reference_g"],
        linestyle="--",
        label=f"Reference {result['reference_g']:.0f} g"
    )

    plt.xlabel("Weight (g)")
    plt.ylabel("Frequency")
    plt.title(f"Weight Distribution - {load_kg} kg")
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        plot_dir / "weight_distribution.png",
        dpi=160
    )

    plt.close()

    # 3. Error terhadap waktu
    plt.figure(figsize=(10, 5))

    plt.plot(
        df["time_s"],
        df["error_g"],
        linewidth=1
    )

    plt.axhline(
        0,
        linestyle="--"
    )

    plt.xlabel("Time (s)")
    plt.ylabel("Error (g)")
    plt.title(f"Measurement Error - {load_kg} kg")
    plt.grid(alpha=0.25)
    plt.tight_layout()

    plt.savefig(
        plot_dir / "error_vs_time.png",
        dpi=160
    )

    plt.close()

    # 4. Boxplot
    plt.figure(figsize=(6, 5))

    plt.boxplot(
        df["weight_g"]
    )

    plt.axhline(
        result["reference_g"],
        linestyle="--",
        label=f"Reference {result['reference_g']:.0f} g"
    )

    plt.ylabel("Weight (g)")
    plt.title(f"Measurement Distribution - {load_kg} kg")
    plt.grid(
        axis="y",
        alpha=0.25
    )
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        plot_dir / "boxplot.png",
        dpi=160
    )

    plt.close()


def save_comparison(results):
    comparison_dir = RESULTS_DIR / "comparison"
    comparison_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    df = pd.DataFrame(results)

    df.to_csv(
        comparison_dir / "load_comparison.csv",
        index=False
    )

    # Reference vs rata-rata hasil pengukuran
    plt.figure(figsize=(9, 5))

    plt.plot(
        df["reference_g"],
        df["mean_g"],
        marker="o",
        label="Measured mean"
    )

    plt.plot(
        df["reference_g"],
        df["reference_g"],
        linestyle="--",
        label="Ideal"
    )

    plt.xlabel("Reference Load (g)")
    plt.ylabel("Measured Weight (g)")
    plt.title("Reference Load vs Mean Measurement")
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        comparison_dir / "reference_vs_measured.png",
        dpi=160
    )

    plt.close()

    # Error tiap beban
    plt.figure(figsize=(9, 5))

    plt.plot(
        df["reference_g"],
        df["mean_absolute_error_g"],
        marker="o"
    )

    plt.xlabel("Reference Load (g)")
    plt.ylabel("Mean Absolute Error (g)")
    plt.title("Mean Absolute Error by Load")
    plt.grid(alpha=0.25)
    plt.tight_layout()

    plt.savefig(
        comparison_dir / "absolute_error_by_load.png",
        dpi=160
    )

    plt.close()

    # Variasi pembacaan tiap beban
    plt.figure(figsize=(9, 5))

    plt.plot(
        df["reference_g"],
        df["std_g"],
        marker="o"
    )

    plt.xlabel("Reference Load (g)")
    plt.ylabel("Standard Deviation (g)")
    plt.title("Measurement Variation by Load")
    plt.grid(alpha=0.25)
    plt.tight_layout()

    plt.savefig(
        comparison_dir / "standard_deviation_by_load.png",
        dpi=160
    )

    plt.close()

    # Error relatif
    plt.figure(figsize=(9, 5))

    plt.plot(
        df["reference_g"],
        df["mean_relative_error_percent"],
        marker="o"
    )

    plt.xlabel("Reference Load (g)")
    plt.ylabel("Mean Relative Error (%)")
    plt.title("Relative Error by Load")
    plt.grid(alpha=0.25)
    plt.tight_layout()

    plt.savefig(
        comparison_dir / "relative_error_by_load.png",
        dpi=160
    )

    plt.close()


def main():
    print("\nHX711 LOAD CELL EXPERIMENT")
    print("=" * 40)

    results = []

    for load_kg in LOADS:
        print(f"\nProcessing {load_kg} kg...")

        df, raw_samples = load_data(load_kg)

        df, result = analyze_data(
            df,
            load_kg,
            raw_samples
        )

        save_load_results(
            df,
            result,
            load_kg
        )

        results.append(result)

        print(
            f"  Raw/valid: "
            f"{result['raw_samples']}/{result['valid_samples']}"
        )

        print(
            f"  Mean    : {result['mean_g']:.2f} g"
        )

        print(
            f"  Std     : {result['std_g']:.2f} g"
        )

        print(
            f"  MAE     : "
            f"{result['mean_absolute_error_g']:.2f} g"
        )

    save_comparison(results)

    print("\nAnalysis selesai.")
    print(
        f"Hasil tersimpan di: {RESULTS_DIR}"
    )


if __name__ == "__main__":
    main()