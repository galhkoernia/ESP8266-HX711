# HX711 Load Cell Data Analysis

## Wiring Preview

<p align="center">
  <img src="docs/esp8266-wiring-loadcell-5v.png" alt="Wiring Preview" width="100%">
</p>

## Overview

Project ini memisahkan tiga tahap pengolahan data load cell:

1. **Data acquisition** — ESP8266 membaca HX711; `tools/record_serial.py`
   menunggu kalibrasi ESP lalu merekam pembacaan RAW dan massa dari Serial.
2. **Experiment dataset** — dataset dipilih dan diberi label berdasarkan
   kondisi eksperimen yang benar-benar dilakukan.
3. **Advanced analysis** — `analysis/analyze_experiment.py` mengolah dataset
   eksperimen dalam format berat gram dan menyimpan statistik serta grafik.

`tools/analyze_data.py` menyediakan inspeksi dan statistik dasar. Tidak ada
klasifikasi otomatis berdasarkan nilai RAW, dan project ini tidak menggunakan
machine learning.

## Hardware

Firmware dalam repository menggunakan:

- ESP8266 NodeMCU
- HX711
- Load cell / beam load cell
- OLED berbasis SSD1306, ukuran 128 × 64

Pin yang ditentukan di firmware: HX711 DOUT pada D6 dan SCK pada D5; OLED SDA
pada D2 dan SCL pada D1. Firmware memakai alamat OLED `0x3C`. Hubungkan load
cell ke terminal HX711 sesuai dokumentasi komponen; warna kabel dapat berbeda
antar load cell.

## Firmware

Firmware membaca HX711 dan mengirim pembacaan lewat Serial pada 115200 baud.
Setelah kalibrasi berhasil, firmware mencetak marker `[CALIBRATION_DONE]`,
lalu mengeluarkan pengukuran dalam bentuk:

```text
ADC = -1300.5 counts | Massa = 25.4 g
```

Recorder mengabaikan semua pesan sebelum marker dan hanya menyimpan baris
pengukuran. Python tidak melakukan kalibrasi atau menghitung ulang massa.

## Python Tools

Dependency Python tercantum di [tools/requirements.txt](tools/requirements.txt).
Panduan lebih rinci tersedia di [tools/README.md](tools/README.md).

### `tools/record_serial.py`

Membuka port Serial, meneruskan perintah `z`/`c` yang diketik pada terminal,
menunggu marker kalibrasi, lalu menambahkan pengukuran ke CSV secara realtime
dengan timestamp UTC dari komputer. Output default adalah `data/raw_data.csv`.
Recorder tidak menambahkan label beban atau mengubah RAW menjadi berat; massa
pada CSV berasal dari firmware.

### `tools/analyze_data.py`

Memeriksa CSV dan satu kolom numerik: jumlah baris, pembacaan valid, nilai
kosong/tidak valid, mean, minimum, maksimum, dan standar deviasi sampel.
Ringkasan dicetak ke terminal; script ini tidak membuat file hasil atau
membandingkan data dengan beban referensi. Kolom default mendukung `raw` dari
format terbaru, `raw_value` dan `weight_g` dari file lama.

## Experiment Dataset

Dataset analisis ditempatkan secara sadar oleh pengguna di
`analysis/data/beban_1`, `beban_2`, dan `beban_3`. Nama ini hanya membedakan
wadah dataset dan tidak menyatakan massa referensi. Setiap folder berisi
`load_cell_data.csv` dengan kolom `timestamp_ms`, `weight_g`, dan opsional
`raw`. Nilai sensor asli tetap tersimpan. Jika folder bernama netral belum
tersedia, skrip memakai input lama `analysis/data/1kg`, `2kg`, dan `3kg`
sebagai sumber urutan `beban_1`, `beban_2`, dan `beban_3`; nama lama hanya
jalur kompatibilitas dan tidak ditafsirkan sebagai massa.

## Preprocessing and Analysis

`analysis/clean_data.py` dan `analysis/analyze_experiment.py` menjalankan
validasi, sorting timestamp, pembuangan timestamp duplikat, deteksi sesi
berdasarkan gap waktu, rolling stability (mean, median, standard deviation,
MAD, perubahan antar-sampel, dan perubahan rolling median), penapisan outlier robust opsional, lalu
pemilihan steady-state yang memenuhi durasi minimum. Default session gap
minimum 30 detik (atau 10 kali interval sampling median jika lebih besar),
window 15 sampel, dan durasi steady-state minimum 10 detik. Parameter ini
berdasarkan waktu/sinyal, bukan target massa. Kolom `weight_g` tidak diganti;
hasil membawa flag per baris agar pilihan dapat ditinjau.

Analisis melaporkan mean, median, minimum, maksimum, range, standar deviasi,
CV, interval sampling, serta jumlah data sebelum dan sesudah pemilihan.
Tidak ada massa referensi yang ditebak dari nama dataset dan tidak ada MAE
atau error absolut/relatif. Jika diperlukan, massa referensi harus diberikan
secara eksplisit dari catatan/config eksperimen.

## Data Flow

```text
ESP8266 + HX711
       ↓
     Serial
       ↓
tools/record_serial.py
       ↓
Raw acquisition data (data/raw_data_v2.csv)
       ↓
tools/analyze_data.py (inspeksi/statistik dasar opsional)
       ↓
Dataset yang dipilih manual (beban_1 ... beban_3)
       ↓
analysis/clean_data.py / analysis/analyze_experiment.py
       ↓
analysis/results/
       ↓
analysis/results/comparison/
```

Pemilihan dan pelabelan dataset dilakukan secara eksplisit berdasarkan
eksperimen, bukan inferensi dari nilai RAW.

## Installation

Jalankan dari root repository:

```powershell
python -m pip install -r tools\requirements.txt
```

File requirements berisi `pyserial`, `pandas`, `numpy`, dan `matplotlib`.

## Usage

### 1. Rekam Serial

Jalankan recorder sebelum memulai tare. Karena port serial hanya dapat dibuka
oleh satu aplikasi, kirim `z` dan `c` dengan mengetikkannya pada terminal
recorder (diikuti Enter), bukan melalui Arduino Serial Monitor:

```powershell
python tools\record_serial.py --port COM4
```

`--port`, `--baudrate`, dan `--output` tersedia; nilai default masing-masing
adalah `COM4`, `115200`, dan `data/raw_data.csv`. Recorder menunggu marker
kalibrasi, lalu menyimpan setiap baris `ADC = ... counts | Massa = ... g`.
Tekan `Ctrl+C` untuk berhenti.

### 2. Analisis dasar

```powershell
python tools\analyze_data.py
python tools\analyze_data.py --input data\raw_data.csv
```

Argumen yang tersedia adalah `--input` dan `--value-column`. Analisis dasar
mencetak statistik ke terminal. Dari prompt di folder `analysis`, panggil
tool dengan path relatif berikut, misalnya untuk inspeksi data dataset:

```powershell
python ..\tools\analyze_data.py --input data\1kg\load_cell_data.csv --value-column weight_g
```

### 3. Analisis eksperimen

Setelah dataset tersedia di `analysis/data/beban_1`, `beban_2`, dan
`beban_3`, jalankan:

```powershell
python analysis\analyze_experiment.py
```

Preprocessing mandiri dapat dijalankan dengan
`python analysis\clean_data.py`. Kedua skrip menerima
`--session-gap-seconds`, `--window-size`, `--min-steady-seconds`, dan
`--keep-outliers`. Skrip berhenti dengan error yang jelas bila input dataset
tidak ditemukan atau kolom wajib tidak tersedia.

## Output

Recorder menambahkan baris ke CSV pengukuran dengan format:

```csv
timestamp,raw,mass_g
2026-11-30T15:52:44.226+00:00,-1300.5,25.4
```

Timestamp adalah waktu UTC dari komputer. Data baru hanya direkam setelah
`[CALIBRATION_DONE]` dan CSV yang sudah ada hanya dapat ditambahkan jika
header-nya cocok. `analyze_data.py` tidak menyimpan output file.

Untuk setiap dataset, advanced analysis menghasilkan `processed_data.csv`,
`cleaning_summary.csv`, `statistics.csv`, `session_summary.csv`,
`selected_segments.csv`, dan enam plot diagnostik di
`analysis/results/beban_<n>/plots/`: raw weight/time, mask steady-state,
selected data/time, rolling standard deviation, histogram, dan boxplot.
Perbandingan statistik tanpa massa referensi disimpan sebagai
`analysis/results/comparison/load_comparison.csv` dan dua plot PNG.

## Project Structure

```text
.
├── README.md
├── docs/
│   ├── DATA_PIPELINE.md
│   └── EXPERIMENT_WORKFLOW.md
├── firmware/
│   └── esp8266_hx711_oled/
│       └── esp8266_hx711_oled.ino
├── tools/
│   ├── README.md
│   ├── analyze_data.py
│   ├── record_serial.py
│   └── requirements.txt
├── data/
│   ├── .gitkeep
│   ├── load_cell_data.csv
│   └── raw_data_v2.csv          # dibuat saat recording
└── analysis/
    ├── analyze_experiment.py
    ├── clean_data.py
    ├── data/
    │   ├── beban_1/
    │   ├── beban_2/
    │   └── beban_3/
    └── results/
        ├── beban_1/
        ├── beban_2/
        ├── beban_3/
        └── comparison/
```

`raw_data.csv` dan file hasil eksperimen/analisis dibuat atau diisi saat
digunakan; folder dataset bukan tujuan otomatis recorder. Analisis menulis
hanya di `analysis/results/beban_1`, `beban_2`, `beban_3`, dan
`analysis/results/comparison`; file input tidak ditimpa.

## Workflow Eksperimen

1. Jalankan `tools/record_serial.py` sebelum tare dan kirim `z` lalu `c`
   melalui terminal recorder.
2. Setelah firmware mencetak `[CALIBRATION_DONE]`, pengukuran tersimpan
   otomatis ke CSV.
3. Jalankan inspeksi dasar untuk memeriksa pembacaan.
4. Siapkan tiga dataset dalam folder `analysis/data/beban_1` sampai
   `beban_3`, masing-masing dengan `load_cell_data.csv` dan kolom
   `timestamp_ms`, `weight_g`, serta opsional `raw`. Nama folder hanya ID.
5. Jalankan `analysis/analyze_experiment.py`, lalu periksa ringkasan sesi,
   segmen terpilih, dan keenam plot diagnostik sebelum menafsirkan hasil.

Kalibrasi massa tetap dilakukan firmware. CSV recorder berformat
`timestamp_ms,raw,weight_g`; dataset analisis lanjutan tetap memerlukan
`timestamp_ms,weight_g`. Detail alur dan batas tiap tahap ada di
[docs/DATA_PIPELINE.md](docs/DATA_PIPELINE.md) dan
[docs/EXPERIMENT_WORKFLOW.md](docs/EXPERIMENT_WORKFLOW.md).

## Data Analysis

Selain membaca load cell, project ini menyediakan pipeline Python untuk
karakterisasi dan analisis performa pengukuran HX711.

```text
Raw Data
→ Data Validation
→ Outlier Screening
→ Descriptive Statistics
→ Error Analysis
→ Precision
→ Repeatability
→ Calibration & Linearity
→ Offline Correction
→ Visualization
```

## Experimental Data

Analisis menggunakan data pengukuran untuk lima beban referensi:

- 100 g
- 200 g
- 300 g
- 400 g
- 500 g

File input berada di `data/raw/`. Data mentah tidak diubah selama analisis;
hasil audit dan koreksi disimpan sebagai file terpisah.

## Analysis Results

Ringkasan terbaru pada `results/tables/data_audit_summary.csv` mencatat
148 data valid dari 148 data, tanpa data tidak valid dan tanpa outlier IQR.
Precision CV berada pada rentang 0.159–0.486%.

Regresi menghasilkan slope 0.870865, intercept 9.328387 g, dan R² 0.999960.
Pada lima mean beban yang sama, hasil sebelum koreksi memiliki MAE 29.412 g,
RMSE 34.630 g, dan maximum error 11.200%. Setelah koreksi offline, MAE
menjadi 0.752 g, RMSE 0.893 g, dan maximum corrected error 0.399%.

Hasil setelah koreksi dihitung pada data kalibrasi yang juga digunakan untuk
membentuk model regresi. Karena itu, hasil tersebut belum merupakan validasi
independen atau bukti performa final alat.

## Calibration

Model regresi yang digunakan:

```text
y = 0.870865x + 9.328387
```

Persamaan koreksi offline:

```text
x_corrected = (y - 9.328387) / 0.870865
```

Model ini digunakan untuk mengurangi systematic error pada hasil pengukuran.
Koreksi saat ini merupakan analisis offline dan belum diterapkan sebagai
validasi firmware.

## Visualization

Grafik tersimpan di `results/figures/`:

1. `measurement_vs_reference.png` — Hubungan Massa Referensi dan Hasil
   Pengukuran
2. `measurement_error.png` — Error Pengukuran terhadap Massa Referensi
3. `calibration_comparison.png` — Perbandingan Hasil Pengukuran Sebelum dan
   Sesudah Kalibrasi

![Hubungan Massa Referensi dan Hasil Pengukuran](results/figures/measurement_vs_reference.png)

![Error Pengukuran terhadap Massa Referensi](results/figures/measurement_error.png)

![Perbandingan Hasil Pengukuran Sebelum dan Sesudah Kalibrasi](results/figures/calibration_comparison.png)

## Analysis Usage

Jalankan pipeline analisis dari root repository:

```powershell
python -m analysis.analyze_experiment
```

Visualisasi yang sudah tersimpan juga dapat dibuat ulang secara mandiri:

```powershell
python -m analysis.visualization
```

Pipeline menulis ringkasan audit, accuracy, hasil kalibrasi, dan perbandingan
ke `results/tables/`, serta grafik ke `results/figures/`.

## Next Step

Tahap berikutnya adalah mengumpulkan pengukuran baru setelah kalibrasi
diterapkan. Data post-calibration tersebut akan digunakan untuk mengevaluasi
accuracy, precision, dan repeatability secara independen dari data yang
digunakan untuk membentuk model kalibrasi.

## Group Members 7

| Name | NIM |
|---|---|
| Nur Faizah Fidaroaini | 23030224110 |
| Pinky Vastya Audy Marcheilla  | 23030224123 |
| Maura Aqila Salsabila   | 23030224004 |
| Liliana Sastrawati | 23030224107 |
| Galuh Kurnia Pratama | 23030224105 |

## Project Documentation

This project is more than a technical implementation; it is also a record of our final collaboration as a group before graduation. Through this project, we worked together on hardware integration, data acquisition, calibration, experimentation, and performance analysis.

## A Final Note

> **Built with wires, numbers, late nights, and a lot of patience.**
>
> What started as another project became one of the last things we built together before graduation. Every connection, measurement, error, correction, and line of code is part of the process we went through as a team.
>
> **The project may be finished, but the memories of building it together will stay.**
>
> *One last project. One more chapter. Built together before we graduate.*