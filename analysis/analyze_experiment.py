import pandas as pd

from analysis.config import (
    RAW_DIR,
    PROCESSED_DIR,
    TABLES_DIR,
    FIGURES_DIR,
    REFERENCE_MASS,
    REQUIRED_COLUMNS,
    MIN_VALID_ROWS,
)

from analysis.preprocessing import (
    check_columns,
    clean_numeric_columns,
    remove_invalid_rows,
    detect_outliers_iqr,
)

from analysis.statistics import (
    calculate_statistics,
    calculate_error,
    summarize_error,
)

from analysis.precision import calculate_precision

from analysis.repeatability import calculate_repeatability

from analysis.calibration import calculate_calibration

from analysis.accuracy import calculate_accuracy_metrics

from analysis.visualization import create_calibration_figures


def get_experiment_name(file_path):
    """Ambil nama eksperimen dari nama file."""
    return file_path.stem.lower()


def print_basic_summary(name, df, reference_mass):
    """Tampilkan ringkasan data."""
    measured = df["mass_g"]

    print(f"\n{'=' * 60}")
    print(f"Eksperimen : {name}")
    print(f"Referensi  : {reference_mass:.1f} g")
    print(f"Jumlah data: {len(df)}")

    print("\nStatistik massa:")
    print(f"  Mean     : {measured.mean():.3f} g")
    print(f"  Std      : {measured.std():.3f} g")
    print(f"  Minimum  : {measured.min():.3f} g")
    print(f"  Maximum  : {measured.max():.3f} g")
    print(f"  Median   : {measured.median():.3f} g")


def analyze_file(file_path):
    name = get_experiment_name(file_path)

    if name not in REFERENCE_MASS:
        print(f"[SKIP] Referensi tidak ditemukan: {file_path.name}")
        return None

    reference_mass = REFERENCE_MASS[name]

    print(f"\nMembaca: {file_path.name}")

    df = pd.read_csv(file_path)

    # Cek struktur CSV
    check_columns(df, REQUIRED_COLUMNS)

    raw_rows = len(df)

    # Pastikan kolom angka benar
    df = clean_numeric_columns(df)

    # Buang hanya baris yang tidak bisa dibaca
    df, invalid_rows = remove_invalid_rows(df)

    if len(df) < MIN_VALID_ROWS:
        print("[SKIP] Data terlalu sedikit untuk dianalisis.")
        return None

    # Tandai outlier, belum dihapus
    df, outlier_info = detect_outliers_iqr(df, "mass_g")

    # Hitung statistik dasar
    stats = calculate_statistics(df)

    # Hitung error terhadap referensi
    df = calculate_error(df, reference_mass)

    # Ringkas hasil error
    error_summary = summarize_error(df)

    # Hitung precision
    precision = calculate_precision(df)

    # Hitung repeatability
    repeatability = calculate_repeatability(df)

    outlier_count = int(df["is_outlier"].sum())

    print_basic_summary(
        name,
        df,
        reference_mass,
    )

    print("\nAudit data:")
    print(f"  Data awal        : {raw_rows}")
    print(f"  Data valid       : {len(df)}")
    print(f"  Data tidak valid : {invalid_rows}")
    print(f"  Outlier          : {outlier_count}")

    print("\nBatas outlier IQR:")
    print(f"  Batas bawah : {outlier_info['lower_limit']:.3f} g")
    print(f"  Batas atas  : {outlier_info['upper_limit']:.3f} g")

    print("\nPrecision:")
    print(f"  Mean : {precision['mean_g']:.3f} g")
    print(f"  SD   : {precision['std_g']:.3f} g")
    print(f"  CV   : {precision['cv_percent']:.3f} %")

    print("\nRepeatability:")
    print(
        f"  Mean : {repeatability['repeatability_mean_g']:.3f} g"
    )
    print(
        f"  SD   : {repeatability['repeatability_std_g']:.3f} g"
    )
    print(
        f"  CV   : {repeatability['repeatability_cv_percent']:.3f} %"
    )

    # Simpan hasil audit
    output_file = PROCESSED_DIR / f"{name}_audit.csv"
    df.to_csv(output_file, index=False)

    return {
        "experiment": name,
        "reference_mass": reference_mass,
        "raw_rows": raw_rows,
        "valid_rows": len(df),
        "invalid_rows": invalid_rows,
        "outliers": outlier_count,

        "mean_g": stats["mean_g"],
        "std_g": stats["std_g"],
        "min_g": stats["min_g"],
        "max_g": stats["max_g"],
        "median_g": stats["median_g"],

        "mean_error_g": error_summary["mean_error_g"],
        "mae_g": error_summary["mae_g"],
        "max_absolute_error_g": error_summary["max_absolute_error_g"],
        "mean_error_percent": error_summary["mean_error_percent"],
        "max_error_percent": error_summary["max_error_percent"],

        "cv_percent": precision["cv_percent"],
    }


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(RAW_DIR.glob("*.csv"))

    if not files:
        print("Tidak ada file CSV di data/raw/")
        return

    results = []

    print("HX711 LOAD CELL - DATA AUDIT")
    print("=" * 60)

    for file_path in files:
        result = analyze_file(file_path)

        if result is not None:
            results.append(result)

    if not results:
        print("\nTidak ada data yang berhasil dianalisis.")
        return

    summary_df = pd.DataFrame(results)

    accuracy = calculate_accuracy_metrics(summary_df)
    calibration = calculate_calibration(accuracy["table"])
    figure_files = create_calibration_figures(
        calibration["table"],
        FIGURES_DIR,
    )

    print("\n" + "=" * 60)
    print("ERROR DAN AKURASI")
    print("=" * 60)
    print(f"Bias              : {accuracy['bias_g']:.3f} g")
    print(f"MAE               : {accuracy['mae_g']:.3f} g")
    print(f"RMSE              : {accuracy['rmse_g']:.3f} g")
    print(f"Mean error        : {accuracy['mean_error_percent']:.3f} %")
    print(f"Maximum error     : {accuracy['max_error_percent']:.3f} %")

    print("\n" + "=" * 60)
    print("KALIBRASI DAN LINEARITAS")
    print("=" * 60)
    print(
        f"Persamaan : y = {calibration['slope']:.6f}x "
        f"+ {calibration['intercept']:.6f}"
    )
    print(f"Slope     : {calibration['slope']:.6f}")
    print(f"Intercept : {calibration['intercept']:.6f} g")
    print(f"R²        : {calibration['r_squared']:.6f}")

    print("\nPersamaan koreksi:")
    print(
        f"x = (y - {calibration['intercept']:.6f}) "
        f"/ {calibration['slope']:.6f}"
    )

    print("\nHasil setelah koreksi:")
    print(f"MAE       : {calibration['mae_corrected_g']:.3f} g")
    print(f"RMSE      : {calibration['rmse_corrected_g']:.3f} g")
    print(
        "Max error : "
        f"{calibration['max_corrected_error_percent']:.3f} %"
    )

    print("\nHASIL SETELAH KOREKSI KALIBRASI")
    print(f"Bias      : {calibration['bias_corrected_g']:.3f} g")
    print(f"MAE       : {calibration['mae_corrected_g']:.3f} g")
    print(f"RMSE      : {calibration['rmse_corrected_g']:.3f} g")
    print(
        f"Max error : "
        f"{calibration['max_corrected_error_percent']:.3f} %"
    )

    # Simpan hasil kalibrasi per beban
    calibration_table = calibration["table"]

    calibration_table.to_csv(
        TABLES_DIR / "calibration_results.csv",
        index=False,
    )

    comparison_df = calibration_table[
        [
            "reference_mass",
            "mean_g",
            "error_g",
            "error_percent",
            "corrected_mass_g",
            "corrected_error_g",
            "corrected_error_percent",
        ]
    ].copy()

    comparison_df = comparison_df.rename(
        columns={
            "reference_mass": "reference_g",
            "mean_g": "raw_mean_g",
            "error_g": "raw_error_g",
            "error_percent": "raw_error_percent",
        }
    )

    comparison_file = TABLES_DIR / "calibration_comparison.csv"
    comparison_df.to_csv(comparison_file, index=False)

    accuracy["table"].to_csv(
        TABLES_DIR / "accuracy_results.csv",
        index=False,
    )

    print("\nPERBANDINGAN PER BEBAN")
    print(
        calibration_table[
            [
                "reference_mass",
                "mean_g",
                "corrected_mass_g",
                "corrected_error_g",
                "corrected_error_percent",
            ]
        ].to_string(index=False)
    )

    print("\nFile hasil:")
    print(TABLES_DIR / "calibration_results.csv")
    print(comparison_file)
    print("\nGrafik:")
    for figure_file in figure_files:
        print(figure_file)

    summary_file = TABLES_DIR / "data_audit_summary.csv"
    summary_df.to_csv(summary_file, index=False)

    print(f"\n{'=' * 60}")
    print("AUDIT SELESAI")
    print(f"Hasil ringkasan: {summary_file}")

    print("\nRingkasan:")
    print(
        summary_df[
            [
                "experiment",
                "reference_mass",
                "valid_rows",
                "outliers",
                "mean_g",
                "std_g",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()