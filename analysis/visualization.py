import pandas as pd
import matplotlib.pyplot as plt

from analysis.config import FIGURES_DIR, TABLES_DIR


def create_calibration_figures(calibration_table, figures_dir):
    """Buat grafik pengukuran dan hasil koreksi kalibrasi."""
    figures_dir.mkdir(parents=True, exist_ok=True)

    reference = calibration_table["reference_mass"]
    measured = calibration_table["mean_g"]
    x_line = [reference.min(), reference.max()]
    ideal_line = x_line

    figure, axis = plt.subplots(figsize=(8, 6))
    axis.plot(
        x_line,
        ideal_line,
        linestyle="--",
        color="gray",
        label="Ideal (y = x)",
    )
    axis.plot(
        reference,
        calibration_table["calibration_prediction_g"],
        linestyle="-.",
        label="Regresi kalibrasi",
    )
    axis.scatter(reference, measured, label="Hasil pengukuran")
    axis.set_title("Hubungan Massa Referensi dan Hasil Pengukuran")
    axis.set_xlabel("Massa referensi (g)")
    axis.set_ylabel("Massa rata-rata terukur (g)")
    axis.grid(True, alpha=0.3)
    axis.legend()
    figure.tight_layout()
    measurement_path = figures_dir / "measurement_vs_reference.png"
    figure.savefig(measurement_path, dpi=300)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(8, 6))
    axis.axhline(0, color="gray", linestyle="--", label="Error nol")
    axis.scatter(
        calibration_table["reference_mass"],
        calibration_table["error_g"],
        label="Error sebelum kalibrasi",
    )
    axis.set_title("Error Pengukuran terhadap Massa Referensi")
    axis.set_xlabel("Massa referensi (g)")
    axis.set_ylabel("Error pengukuran (g)")
    axis.grid(True, alpha=0.3)
    axis.legend()
    figure.tight_layout()
    error_path = figures_dir / "measurement_error.png"
    figure.savefig(error_path, dpi=300)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(8, 6))
    axis.plot(
        x_line,
        ideal_line,
        linestyle="--",
        color="gray",
        label="Ideal (y = x)",
    )
    axis.plot(
        reference,
        measured,
        marker="o",
        label="Hasil pengukuran sebelum kalibrasi",
    )
    axis.plot(
        calibration_table["reference_mass"],
        calibration_table["corrected_mass_g"],
        marker="s",
        label="Hasil pengukuran setelah kalibrasi",
    )
    axis.set_title(
        "Perbandingan Hasil Pengukuran Sebelum dan Sesudah Kalibrasi"
    )
    axis.set_xlabel("Massa referensi (g)")
    axis.set_ylabel("Massa hasil pengukuran (g)")
    axis.grid(True, alpha=0.3)
    axis.legend()
    figure.tight_layout()
    comparison_path = figures_dir / "calibration_comparison.png"
    figure.savefig(comparison_path, dpi=300)
    plt.close(figure)

    return measurement_path, error_path, comparison_path


def main():
    calibration_file = TABLES_DIR / "calibration_results.csv"

    if not calibration_file.exists():
        raise FileNotFoundError(
            f"Tabel kalibrasi tidak ditemukan: {calibration_file}"
        )

    calibration_table = pd.read_csv(calibration_file)
    figure_files = create_calibration_figures(
        calibration_table,
        FIGURES_DIR,
    )

    for figure_file in figure_files:
        print(f"Grafik berhasil diperbarui: {figure_file}")


if __name__ == "__main__":
    main()
