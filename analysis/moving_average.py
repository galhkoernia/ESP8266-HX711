"""Analyze trailing moving averages for the original load-cell datasets."""

from datetime import time
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analysis.config import (
    FIGURES_DIR,
    RAW_DIR,
    REFERENCE_MASS,
    REPORTS_DIR,
    RESULTS_DIR,
    TABLES_DIR,
)


WINDOWS = (1, 10, 50)
EXPECTED_ROWS = 100
REQUIRED_COLUMNS = ("timestamp", "mass_g")
NUMERIC_COLUMNS = ("adc_counts", "mass_g", "spread_counts")
EXTENDED_FILENAME = "all_extended_labeled.csv"

SUMMARY_COLUMNS = [
    "nominal_g",
    "N",
    "n",
    "mean_g",
    "std_g",
    "min_g",
    "max_g",
    "rms_noise_g",
    "range_g",
    "bias_g",
    "MAE_g",
    "RMSE_g",
    "maximum_absolute_error_g",
    "CV_percent",
]


def _warn(message):
    print(f"[WARNING] {message}")


def _parse_timestamp(value):
    if pd.isna(value):
        return np.nan, False

    text = str(value).strip()
    if not text:
        return np.nan, False

    try:
        parsed_time = time.fromisoformat(text)
        seconds = (
            parsed_time.hour * 3600
            + parsed_time.minute * 60
            + parsed_time.second
            + parsed_time.microsecond / 1_000_000
        )
        return seconds, True
    except ValueError:
        pass

    try:
        timestamp = pd.Timestamp(text)
    except (TypeError, ValueError, OverflowError):
        return np.nan, False

    if pd.isna(timestamp):
        return np.nan, False
    try:
        return timestamp.value / 1_000_000_000, False
    except (OverflowError, ValueError):
        return np.nan, False


def parse_timestamps(values):
    """Return sortable seconds and whether the series uses clock-only times."""
    parsed = [_parse_timestamp(value) for value in values]
    seconds = np.array([item[0] for item in parsed], dtype=float)
    clock_only = all(
        is_clock for value, (_, is_clock) in zip(values, parsed)
        if pd.notna(value) and str(value).strip()
    )

    if clock_only:
        offset = 0.0
        previous = None
        for index, current in enumerate(seconds):
            if not np.isfinite(current):
                continue
            if previous is not None and current + offset < previous - 12 * 3600:
                offset += 24 * 3600
            seconds[index] += offset
            previous = seconds[index]

    return pd.Series(seconds, index=values.index, dtype=float), clock_only


def calculate_moving_average(values, window):
    """Calculate a trailing MA and leave output empty until its window is full."""
    return values.rolling(window=window, min_periods=window).mean()


def summarize_series(values, nominal_mass):
    """Calculate descriptive, centered-noise, and reference-error metrics."""
    measurements = pd.to_numeric(values, errors="coerce").to_numpy(dtype=float)
    measurements = measurements[np.isfinite(measurements)]
    n = len(measurements)

    if n == 0:
        return {
            "n": 0,
            "mean_g": np.nan,
            "std_g": np.nan,
            "min_g": np.nan,
            "max_g": np.nan,
            "rms_noise_g": np.nan,
            "range_g": np.nan,
            "bias_g": np.nan,
            "MAE_g": np.nan,
            "RMSE_g": np.nan,
            "maximum_absolute_error_g": np.nan,
            "CV_percent": np.nan,
        }

    mean = float(np.mean(measurements))
    errors = measurements - nominal_mass
    absolute_errors = np.abs(errors)
    std = float(np.std(measurements, ddof=1)) if n > 1 else np.nan

    return {
        "n": n,
        "mean_g": mean,
        "std_g": std,
        "min_g": float(np.min(measurements)),
        "max_g": float(np.max(measurements)),
        "rms_noise_g": float(np.sqrt(np.mean((measurements - mean) ** 2))),
        "range_g": float(np.max(measurements) - np.min(measurements)),
        "bias_g": float(np.mean(errors)),
        "MAE_g": float(np.mean(absolute_errors)),
        "RMSE_g": float(np.sqrt(np.mean(errors ** 2))),
        "maximum_absolute_error_g": float(np.max(absolute_errors)),
        "CV_percent": (
            float(std / abs(mean) * 100)
            if n > 1 and mean != 0
            else np.nan
        ),
    }


def _load_dataset(file_path, nominal_mass):
    frame = pd.read_csv(file_path)
    missing_required = [column for column in REQUIRED_COLUMNS if column not in frame]
    if missing_required:
        raise ValueError(
            f"{file_path.name}: kolom wajib tidak ditemukan: "
            f"{', '.join(missing_required)}"
        )

    filename_mass = re.fullmatch(r"(\d+(?:\.\d+)?)gram", file_path.stem.lower())
    if filename_mass is None or float(filename_mass.group(1)) != nominal_mass:
        _warn(
            f"{file_path.name}: nominal dari nama file tidak cocok dengan "
            f"label {nominal_mass:g} g."
        )

    if len(frame) != EXPECTED_ROWS:
        _warn(
            f"{file_path.name}: jumlah baris {len(frame)}, "
            f"sedangkan yang diharapkan {EXPECTED_ROWS}."
        )

    for column in ("index", "timestamp", "adc_counts", "mass_g", "spread_counts"):
        if column not in frame:
            if column == "index":
                print(f"[INFO] {file_path.name}: kolom index tidak tersedia; tidak diperlukan untuk MA.")
            elif column not in REQUIRED_COLUMNS:
                _warn(f"{file_path.name}: kolom audit opsional '{column}' tidak tersedia.")

    original_timestamp = frame["timestamp"]
    timestamp_seconds, clock_only = parse_timestamps(original_timestamp)
    invalid_timestamps = int(timestamp_seconds.isna().sum())
    if invalid_timestamps:
        _warn(
            f"{file_path.name}: {invalid_timestamps} timestamp tidak valid; "
            "baris tersebut tidak dapat diurutkan atau diplot."
        )

    numeric = {}
    for column in NUMERIC_COLUMNS:
        if column not in frame:
            continue
        converted = pd.to_numeric(frame[column], errors="coerce")
        finite = np.isfinite(converted.to_numpy(dtype=float, na_value=np.nan))
        invalid_count = int((~finite).sum())
        numeric[column] = converted.where(finite)
        if invalid_count:
            _warn(
                f"{file_path.name}: {invalid_count} nilai {column} kosong, "
                "bukan numerik, atau non-finite."
            )

    mass = numeric["mass_g"]
    duplicate_timestamps = int(
        (timestamp_seconds.notna() & timestamp_seconds.duplicated(keep=False)).sum()
    )
    if duplicate_timestamps:
        _warn(
            f"{file_path.name}: {duplicate_timestamps} baris memiliki "
            "timestamp duplikat; semua baris dipertahankan."
        )

    original_order = timestamp_seconds.dropna()
    if not original_order.is_monotonic_increasing:
        _warn(f"{file_path.name}: timestamp tidak berurutan; baris diurutkan berdasarkan timestamp.")

    ordered = pd.DataFrame(
        {
            "timestamp_seconds": timestamp_seconds,
            "mass_g": mass,
        }
    )
    ordered = ordered.loc[ordered["timestamp_seconds"].notna()].copy()
    ordered.sort_values("timestamp_seconds", kind="mergesort", inplace=True)
    ordered.reset_index(drop=True, inplace=True)

    valid_mass_count = int(ordered["mass_g"].notna().sum())
    if ordered.empty or valid_mass_count == 0:
        raise ValueError(
            f"{file_path.name}: tidak ada pasangan timestamp dan mass_g "
            "yang valid untuk analisis."
        )

    intervals = ordered["timestamp_seconds"].diff().dropna()
    interval_mean = float(intervals.mean()) if not intervals.empty else np.nan
    interval_median = float(intervals.median()) if not intervals.empty else np.nan
    if not intervals.empty and bool((intervals < 0).any()):
        _warn(f"{file_path.name}: ditemukan interval timestamp negatif setelah pengurutan.")
    if not intervals.empty and bool((intervals == 0).any()) and not duplicate_timestamps:
        _warn(f"{file_path.name}: ditemukan interval sampling nol.")

    print(
        f"{nominal_mass:g} g: n={len(frame)}, "
        f"interval mean={interval_mean:.3f} s"
        if np.isfinite(interval_mean)
        else f"{nominal_mass:g} g: n={len(frame)}, interval mean=tidak tersedia"
    )

    audit = {
        "nominal_g": nominal_mass,
        "file": file_path.name,
        "raw_rows": len(frame),
        "valid_timestamp": int(timestamp_seconds.notna().sum()),
        "invalid_timestamp": invalid_timestamps,
        "valid_mass_g": int(mass.notna().sum()),
        "invalid_mass_g": int(mass.isna().sum()),
        "duplicate_timestamp_rows": duplicate_timestamps,
        "timestamp_sorted": bool(original_order.is_monotonic_increasing),
        "clock_only_timestamp": clock_only,
        "interval_mean_s": interval_mean,
        "interval_median_s": interval_median,
        "interval_min_s": float(intervals.min()) if not intervals.empty else np.nan,
        "interval_max_s": float(intervals.max()) if not intervals.empty else np.nan,
        "missing_columns": ", ".join(
            column
            for column in ("index", "adc_counts", "spread_counts")
            if column not in frame
        ),
    }
    return ordered, audit


def _plot_mass_series(nominal_mass, frame, series_by_window):
    time_seconds = frame["timestamp_seconds"] - frame["timestamp_seconds"].iloc[0]
    figure, axis = plt.subplots(figsize=(10, 5.5))
    for window in WINDOWS:
        values = series_by_window[window]
        valid = values.notna()
        axis.plot(
            time_seconds[valid],
            values[valid],
            label=f"N={window}",
            linewidth=1.5 if window == 1 else 2,
        )
    axis.set_title(f"Mass terhadap Waktu — {nominal_mass:g} g")
    axis.set_xlabel("Time (s)")
    axis.set_ylabel("Mass (g)")
    axis.grid(True, alpha=0.3)
    axis.legend()
    figure.tight_layout()
    path = FIGURES_DIR / f"mass_vs_time_{nominal_mass:g}g.png"
    figure.savefig(path, dpi=200)
    plt.close(figure)
    return path


def _plot_filter_comparison(nominal_mass, frame, series_by_window):
    time_seconds = frame["timestamp_seconds"] - frame["timestamp_seconds"].iloc[0]
    raw_values = series_by_window[1]
    figure, axes = plt.subplots(
        4,
        1,
        figsize=(11, 12),
        sharex=True,
        sharey=True,
    )

    axes[0].plot(
        time_seconds,
        raw_values,
        color="tab:blue",
        linewidth=1.5,
        label="Raw signal (N=1)",
    )
    axes[0].set_title("Raw Signal / N=1 (baseline)")
    axes[0].legend()

    for axis, window, title in (
        (axes[1], 10, "Raw + Moving Average (N=10)"),
        (axes[2], 50, "Raw + Moving Average (N=50)"),
    ):
        axis.plot(
            time_seconds,
            raw_values,
            color="0.65",
            linewidth=1,
            alpha=0.75,
            label="Raw signal (N=1)",
        )
        values = series_by_window[window]
        valid = values.notna()
        axis.plot(
            time_seconds[valid],
            values[valid],
            linewidth=2,
            label=f"Moving average (N={window})",
        )
        axis.set_title(title)
        axis.legend()

    for window in WINDOWS:
        values = series_by_window[window]
        valid = values.notna()
        axes[3].plot(
            time_seconds[valid],
            values[valid],
            linewidth=1.5 if window == 1 else 2,
            label=f"N={window}",
        )
    axes[3].set_title("Direct Comparison: N=1, N=10, and N=50")
    axes[3].legend(ncol=len(WINDOWS))

    for axis in axes:
        axis.set_ylabel("Mass (g)")
        axis.grid(True, alpha=0.25)
    axes[-1].set_xlabel("Time (s)")
    figure.suptitle(
        f"Moving Average Filter Comparison — {nominal_mass:g} g Dataset",
        fontsize=15,
    )
    figure.tight_layout(rect=(0, 0, 1, 0.98))
    path = FIGURES_DIR / "moving_average_filter_comparison.png"
    figure.savefig(path, dpi=250, bbox_inches="tight")
    plt.close(figure)
    return path


def _plot_combined_series(dataset_results):
    figure, axes = plt.subplots(
        len(dataset_results),
        1,
        figsize=(11, 3 * len(dataset_results)),
        sharex=False,
    )
    axes = np.atleast_1d(axes)
    for axis, item in zip(axes, dataset_results):
        frame = item["frame"]
        time_seconds = frame["timestamp_seconds"] - frame["timestamp_seconds"].iloc[0]
        for window in WINDOWS:
            values = item["series"][window]
            valid = values.notna()
            axis.plot(time_seconds[valid], values[valid], label=f"N={window}")
        axis.set_title(f"{item['nominal_g']:g} g")
        axis.set_ylabel("Mass (g)")
        axis.grid(True, alpha=0.3)
    axes[0].legend(ncol=len(WINDOWS))
    axes[-1].set_xlabel("Time (s)")
    figure.suptitle("Perbandingan Moving Average untuk Semua Massa", y=1.002)
    figure.tight_layout()
    path = FIGURES_DIR / "mass_vs_time_all_masses.png"
    figure.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(figure)
    return path


def _plot_metric_comparison(summary, metric, ylabel, filename, title):
    figure, axis = plt.subplots(figsize=(8, 5.5))
    for nominal_mass, group in summary.groupby("nominal_g", sort=True):
        group = group.set_index("N").reindex(WINDOWS)
        axis.plot(
            [str(window) for window in WINDOWS],
            group[metric],
            marker="o",
            label=f"{nominal_mass:g} g",
        )
    axis.set_title(title)
    axis.set_xlabel("N")
    axis.set_ylabel(ylabel)
    axis.grid(True, alpha=0.3)
    axis.legend(title="Nominal mass")
    figure.tight_layout()
    path = FIGURES_DIR / filename
    figure.savefig(path, dpi=200)
    plt.close(figure)
    return path


def _plot_accuracy(summary):
    figure, axes = plt.subplots(2, 1, figsize=(8, 9), sharex=True)
    for metric, axis, title in (
        ("MAE_g", axes[0], "MAE terhadap N"),
        ("RMSE_g", axes[1], "RMSE terhadap N"),
    ):
        for nominal_mass, group in summary.groupby("nominal_g", sort=True):
            group = group.set_index("N").reindex(WINDOWS)
            axis.plot(
                [str(window) for window in WINDOWS],
                group[metric],
                marker="o",
                label=f"{nominal_mass:g} g",
            )
        axis.set_title(title)
        axis.set_ylabel("Error (g)")
        axis.grid(True, alpha=0.3)
        axis.legend(title="Nominal mass")
    axes[-1].set_xlabel("N")
    figure.suptitle("Akurasi terhadap Massa Referensi (lebih kecil lebih baik)")
    figure.tight_layout()
    path = FIGURES_DIR / "accuracy_vs_N.png"
    figure.savefig(path, dpi=200)
    plt.close(figure)
    return path


def _optional_extended_summary():
    matches = sorted((RAW_DIR.parent).rglob(EXTENDED_FILENAME))
    if not matches:
        return None, f"{EXTENDED_FILENAME} tidak ditemukan; analisis tambahan dilewati."

    file_path = matches[0]
    frame = pd.read_csv(file_path)
    required = {"source", "nominal_g", "mass_g"}
    missing = required.difference(frame.columns)
    if missing:
        message = (
            f"{file_path}: kolom wajib untuk perbandingan extended tidak ada: "
            f"{', '.join(sorted(missing))}; analisis tambahan dilewati."
        )
        _warn(message)
        return None, message

    frame["nominal_g"] = pd.to_numeric(frame["nominal_g"], errors="coerce")
    frame["mass_g"] = pd.to_numeric(frame["mass_g"], errors="coerce")
    valid = (
        np.isfinite(frame["nominal_g"].to_numpy(dtype=float, na_value=np.nan))
        & np.isfinite(frame["mass_g"].to_numpy(dtype=float, na_value=np.nan))
    )
    invalid = int((~valid).sum())
    if invalid:
        _warn(
            f"{file_path.name}: {invalid} baris dengan nominal_g atau mass_g "
            "tidak valid tidak masuk statistik tambahan."
        )
    frame = frame.loc[valid].copy()
    rows = []
    for (source, nominal), group in frame.groupby(["source", "nominal_g"], dropna=False):
        metrics = summarize_series(group["mass_g"], float(nominal))
        rows.append(
            {
                "source": source,
                "nominal_g": nominal,
                **metrics,
            }
        )
    return pd.DataFrame(rows), f"Perbandingan tambahan dibuat dari {file_path}."


def _make_report(summary, audit, optional_message):
    nominal_masses = sorted(summary["nominal_g"].unique())
    intervals = [row["interval_mean_s"] for row in audit if np.isfinite(row["interval_mean_s"])]
    average_interval = float(np.mean(intervals)) if intervals else np.nan
    aggregate = summary.groupby("N").agg(
        rms_noise_g=("rms_noise_g", "mean"),
        std_g=("std_g", "mean"),
        range_g=("range_g", "mean"),
        MAE_g=("MAE_g", "mean"),
        RMSE_g=("RMSE_g", "mean"),
    )
    noise_best = int(aggregate["rms_noise_g"].idxmin())
    noise_worst = int(aggregate["rms_noise_g"].idxmax())
    mae_best = int(aggregate["MAE_g"].idxmin())
    mae_worst = int(aggregate["MAE_g"].idxmax())

    lines = [
        "LAPORAN ANALISIS MOVING AVERAGE HX711",
        "=" * 48,
        "",
        "Dataset:",
    ]
    for row in audit:
        lines.append(
            f"- {row['file']}: {row['raw_rows']} baris, "
            f"{row['valid_mass_g']} mass_g valid, "
            f"interval mean {row['interval_mean_s']:.4f} s"
            if np.isfinite(row["interval_mean_s"])
            else f"- {row['file']}: {row['raw_rows']} baris, interval tidak tersedia"
        )
    lines.extend(
        [
            f"- Massa nominal: {', '.join(f'{mass:g} g' for mass in nominal_masses)}",
            f"- Interval sampling rata-rata antar dataset: {average_interval:.4f} s"
            if np.isfinite(average_interval)
            else "- Interval sampling tidak tersedia.",
            "",
            "Metode:",
            "- Setiap N dihitung dari seri mass_g yang sama pada setiap CSV.",
            "- MA trailing: y[k] = mean(x[k-N+1:k+1]); min_periods=N.",
            "- Sampel sebelum window penuh menghasilkan NaN, bukan rata-rata parsial.",
            "- Statistik utama hanya menghitung output finite; n dapat berbeda antar N.",
            "- std_g adalah sample SD (ddof=1). rms_noise_g adalah RMS deviasi "
            "dari mean seri: sqrt(mean((x-mean(x))^2)).",
            "- CV_percent = std_g / abs(mean_g) * 100.",
            "- error_k = measured_k - nominal_g; bias adalah mean error, MAE "
            "mean absolute error, RMSE akar mean kuadrat error.",
            "- Outlier tidak dihapus dan mass_g tidak dikalibrasi ulang.",
            "",
            "Audit data:",
        ]
    )
    for row in audit:
        lines.append(
            f"- {row['nominal_g']:g} g: n={row['raw_rows']}, "
            f"interval mean={row['interval_mean_s']:.4f} s, "
            f"timestamp valid={row['valid_timestamp']}, "
            f"duplikat={row['duplicate_timestamp_rows']}"
            if np.isfinite(row["interval_mean_s"])
            else f"- {row['nominal_g']:g} g: n={row['raw_rows']}, interval tidak tersedia"
        )
    lines.extend(["", "Ringkasan utama per N (rata-rata lintas massa):"])
    for window in WINDOWS:
        row = aggregate.loc[window]
        lines.append(
            f"- N={window}: SD rata-rata={row['std_g']:.4f} g; "
            f"RMS noise rata-rata={row['rms_noise_g']:.4f} g; "
            f"range rata-rata={row['range_g']:.4f} g; "
            f"MAE rata-rata={row['MAE_g']:.4f} g; "
            f"RMSE rata-rata={row['RMSE_g']:.4f} g."
        )

    baseline_noise = aggregate.loc[1, "rms_noise_g"]
    for window in (10, 50):
        changed = aggregate.loc[window, "rms_noise_g"] - baseline_noise
        if baseline_noise != 0:
            percent = abs(changed / baseline_noise) * 100
            direction = "turun" if changed < 0 else "naik"
            noise_effect = f"{direction} {percent:.2f}%"
        else:
            noise_effect = f"berubah sebesar {changed:.4f} g"
        lines.append(
            f"- RMS noise rata-rata N={window} dibanding N=1: {noise_effect}."
        )
    lines.extend(
        [
            "",
            "Pengaruh terhadap noise dan stabilitas:",
            f"- RMS noise rata-rata terendah terdapat pada N={noise_best} "
            f"({aggregate.loc[noise_best, 'rms_noise_g']:.4f} g); tertinggi "
            f"pada N={noise_worst} ({aggregate.loc[noise_worst, 'rms_noise_g']:.4f} g).",
            "- Perubahan SD dan range per massa dapat diperiksa pada "
            "noise_comparison.csv dan moving_average_by_mass.csv.",
            "",
            "Pengaruh terhadap error/akurasi:",
            f"- MAE rata-rata terendah terdapat pada N={mae_best} "
            f"({aggregate.loc[mae_best, 'MAE_g']:.4f} g); tertinggi "
            f"pada N={mae_worst} ({aggregate.loc[mae_worst, 'MAE_g']:.4f} g).",
            "- Smoothing tidak otomatis memperbaiki error terhadap nominal; "
            "bias, MAE, dan RMSE tiap massa dilaporkan terpisah.",
            "",
            "Respons dan settling:",
            "- Dataset berisi rekaman terpisah pada beban nominal yang relatif "
            "konstan dan tidak menyediakan transisi beban bertanda. Measured "
            "response time / settling time karena itu tidak dapat dihitung "
            "secara eksperimental dari dataset ini.",
            "- Perkiraan theoretical moving-average window duration menggunakan "
            f"interval rata-rata {average_interval:.4f} s dan N x interval:"
            if np.isfinite(average_interval)
            else "- Durasi theoretical window tidak dihitung karena interval sampling tidak tersedia.",
        ]
    )
    if np.isfinite(average_interval):
        for window in WINDOWS:
            lines.append(
                f"  N={window}: {window * average_interval:.3f} s "
                f"(theoretical window duration; bukan measured response time)."
            )
    lines.extend(
        [
            "- Jumlah output MA valid minimum lintas massa: MA10="
            f"{int(summary.loc[summary['N'] == 10, 'n'].min())}, MA50="
            f"{int(summary.loc[summary['N'] == 50, 'n'].min())}. Sebelum itu, "
            "MA output tidak didefinisikan (NaN); tabel window menyajikan "
            "statistik input raw awal secara terpisah dari output MA penuh.",
            "",
            "Kesimpulan berbasis angka:",
            f"- N={noise_best} memberi RMS noise rata-rata paling rendah pada "
            f"massa-massa yang dianalisis ({aggregate.loc[noise_best, 'rms_noise_g']:.4f} g).",
            f"- N={mae_best} memberi MAE rata-rata terkecil terhadap nominal "
            f"({aggregate.loc[mae_best, 'MAE_g']:.4f} g); ini dapat berbeda "
            "dari N yang paling menekan noise.",
            "- Durasi window teoritis meningkat seiring N, tetapi data ini "
            "tidak mengukur response time akibat tidak ada uji step beban.",
            "",
            f"Dataset extended: {optional_message}",
            "",
            "File utama: results/tables/moving_average_summary.csv, "
            "moving_average_by_mass.csv, noise_comparison.csv, "
            "accuracy_comparison.csv.",
        ]
    )
    return "\n".join(lines) + "\n"


def run_analysis():
    for directory in (TABLES_DIR, FIGURES_DIR, REPORTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)

    dataset_results = []
    audit_rows = []
    summary_rows = []
    window_rows = []

    print("AUDIT DATA MOVING AVERAGE")
    print("=" * 60)
    for experiment, nominal_mass in REFERENCE_MASS.items():
        file_path = RAW_DIR / f"{experiment}.csv"
        if not file_path.is_file():
            _warn(f"Dataset tidak ditemukan: {file_path}")
            continue

        frame, audit = _load_dataset(file_path, nominal_mass)
        audit_rows.append(audit)
        series_by_window = {
            window: calculate_moving_average(frame["mass_g"], window)
            for window in WINDOWS
        }
        dataset_results.append(
            {
                "nominal_g": nominal_mass,
                "file": file_path.name,
                "frame": frame,
                "series": series_by_window,
                "interval_mean_s": audit["interval_mean_s"],
            }
        )

        for window, values in series_by_window.items():
            metrics = summarize_series(values, nominal_mass)
            summary_rows.append(
                {"nominal_g": nominal_mass, "N": window, **metrics}
            )

        for window in WINDOWS[1:]:
            prefix = frame["mass_g"].iloc[:window - 1]
            for phase, label, values in (
                ("before_full_window", "raw_input", prefix),
                ("full_window_output", f"MA{window}", series_by_window[window]),
            ):
                metrics = summarize_series(values, nominal_mass)
                window_rows.append(
                    {
                        "nominal_g": nominal_mass,
                        "N": window,
                        "phase": phase,
                        "series": label,
                        **metrics,
                    }
                )

        _plot_mass_series(nominal_mass, frame, series_by_window)
        if nominal_mass == 100:
            _plot_filter_comparison(nominal_mass, frame, series_by_window)

    if not dataset_results:
        raise RuntimeError(f"Tidak ada dataset valid ditemukan di {RAW_DIR}.")
    expected_experiments = set(REFERENCE_MASS)
    analyzed_experiments = {
        item["file"].rsplit(".", 1)[0] for item in dataset_results
    }
    missing_experiments = sorted(expected_experiments - analyzed_experiments)
    if missing_experiments:
        raise RuntimeError(
            "Analisis tidak lengkap; file dataset wajib tidak tersedia: "
            + ", ".join(f"{experiment}.csv" for experiment in missing_experiments)
        )

    summary = pd.DataFrame(summary_rows)
    if len(summary) != len(REFERENCE_MASS) * len(WINDOWS):
        raise RuntimeError(
            f"Ringkasan seharusnya memiliki {len(REFERENCE_MASS) * len(WINDOWS)} "
            f"baris, tetapi mendapat {len(summary)}."
        )
    summary.sort_values(["nominal_g", "N"], inplace=True)
    summary_table = summary[
        [
            "nominal_g",
            "N",
            "n",
            "mean_g",
            "std_g",
            "rms_noise_g",
            "range_g",
            "bias_g",
            "MAE_g",
            "RMSE_g",
            "CV_percent",
        ]
    ].copy()
    by_mass = summary[SUMMARY_COLUMNS].copy()
    noise = summary[
        ["nominal_g", "N", "n", "std_g", "rms_noise_g", "range_g", "CV_percent"]
    ].copy()
    accuracy = summary[
        [
            "nominal_g",
            "N",
            "n",
            "bias_g",
            "MAE_g",
            "RMSE_g",
            "maximum_absolute_error_g",
        ]
    ].copy()
    window_comparison = pd.DataFrame(window_rows)

    summary_table.to_csv(TABLES_DIR / "moving_average_summary.csv", index=False)
    by_mass.to_csv(TABLES_DIR / "moving_average_by_mass.csv", index=False)
    noise.to_csv(TABLES_DIR / "noise_comparison.csv", index=False)
    accuracy.to_csv(TABLES_DIR / "accuracy_comparison.csv", index=False)
    pd.DataFrame(audit_rows).to_csv(TABLES_DIR / "moving_average_data_audit.csv", index=False)
    window_comparison.to_csv(TABLES_DIR / "moving_average_window_comparison.csv", index=False)

    extended_summary, optional_message = _optional_extended_summary()
    if extended_summary is not None:
        extended_summary.to_csv(
            TABLES_DIR / "extended_source_comparison.csv",
            index=False,
        )

    _plot_combined_series(dataset_results)
    _plot_metric_comparison(
        summary,
        "std_g",
        "Standard deviation (g)",
        "noise_sd_vs_N.png",
        "Standard Deviation terhadap N",
    )
    _plot_metric_comparison(
        summary,
        "rms_noise_g",
        "RMS noise (g)",
        "noise_rms_vs_N.png",
        "RMS Noise terhadap N",
    )
    _plot_accuracy(summary)

    report = _make_report(summary, audit_rows, optional_message)
    report_path = REPORTS_DIR / "moving_average_report.txt"
    report_path.write_text(report, encoding="utf-8")

    print("\n" + "=" * 60)
    print("MOVING AVERAGE SUMMARY")
    print("=" * 60)
    print(summary.to_string(index=False))
    print(f"\nLaporan: {report_path}")
    print(f"Tabel dan grafik tersimpan di: {RESULTS_DIR}")


def main():
    run_analysis()


if __name__ == "__main__":
    main()
