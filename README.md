# HX711 Load Cell Data Analysis

## Preview Loadcell HX711

<p align="center">
  <img src="docs/esp8266-wiring-loadcell-5v.png" alt="Wiring Preview" width="100%">
</p>

## Overview

Project ini merupakan sistem akuisisi dan analisis data load cell berbasis ESP8266 dan HX711. Project mencakup proses pembacaan sensor, perekaman data, pengolahan dataset eksperimen, serta karakterisasi performa hasil pengukuran.

Pengolahan data dibagi menjadi tiga tahap utama:

1. **Data acquisition** — ESP8266 membaca HX711. `tools/record_serial.py` merekam pembacaan RAW dan massa dari Serial setelah proses kalibrasi pada firmware selesai.
2. **Experiment dataset** — dataset dipilih dan diberi label berdasarkan kondisi eksperimen yang benar-benar dilakukan.
3. **Advanced analysis** — `analysis/analyze_experiment.py` mengolah dataset eksperimen dalam satuan gram dan menghasilkan statistik, evaluasi error, kalibrasi, serta visualisasi.

`tools/analyze_data.py` digunakan untuk inspeksi dan statistik dasar. Project ini tidak menggunakan klasifikasi otomatis berdasarkan nilai RAW dan tidak menggunakan machine learning.

## Hardware

Firmware dalam repository menggunakan:

- ESP8266 NodeMCU
- HX711
- Load cell / beam load cell
- OLED berbasis SSD1306 128 × 64

Pin yang digunakan pada firmware:

- HX711 DOUT → D6
- HX711 SCK → D5
- OLED SDA → D2
- OLED SCL → D1
- OLED address → `0x3C`

Hubungkan load cell ke terminal HX711 sesuai dokumentasi komponen. Warna kabel load cell dapat berbeda antar perangkat, sehingga identifikasi kabel harus mengikuti spesifikasi load cell yang digunakan.

## Firmware

Firmware membaca data dari HX711 dan mengirimkan hasil pengukuran melalui Serial dengan baud rate 115200.

Setelah proses kalibrasi berhasil, firmware mencetak marker:

```text
[CALIBRATION_DONE]
```

Setelah marker tersebut muncul, firmware mengirimkan hasil pengukuran dalam format:

```text
ADC = -1300.5 counts | Massa = 25.4 g
```

Recorder akan mengabaikan pesan sebelum marker kalibrasi dan hanya menyimpan baris pengukuran yang valid.

Proses konversi pembacaan RAW menjadi massa dilakukan oleh firmware. Python tidak melakukan kalibrasi ulang terhadap nilai massa yang berasal dari firmware pada tahap akuisisi.

## Python Tools

Dependency Python tersedia pada:

```text
tools/requirements.txt
```

Panduan penggunaan tools tersedia pada:

```text
tools/README.md
```

### `tools/record_serial.py`

Script ini digunakan untuk merekam data dari Serial secara realtime.

Fungsi utama:

- Membuka koneksi Serial.
- Meneruskan perintah `z` dan `c` dari terminal.
- Menunggu marker `[CALIBRATION_DONE]`.
- Merekam pembacaan setelah kalibrasi selesai.
- Menyimpan timestamp dari komputer.
- Menyimpan nilai RAW dan massa hasil pembacaan firmware ke CSV.

Recorder tidak memberikan label beban secara otomatis dan tidak mengubah nilai RAW menjadi massa.

### `tools/analyze_data.py`

Script ini digunakan untuk inspeksi dan statistik dasar dataset.

Analisis meliputi:

- jumlah data;
- jumlah data valid;
- nilai kosong atau tidak valid;
- mean;
- minimum;
- maksimum;
- standar deviasi.

Ringkasan ditampilkan pada terminal dan tidak digunakan untuk menghasilkan evaluasi error terhadap massa referensi.

Kolom yang didukung mencakup format terbaru seperti `raw`, serta format lama seperti `raw_value` dan `weight_g`.

## Experiment Dataset

Dataset eksperimen digunakan sebagai input untuk analisis lanjutan.

Pada tahap analisis sebelumnya, data pengukuran digunakan untuk lima beban referensi:

- 100 g
- 200 g
- 300 g
- 400 g
- 500 g

Nilai pengukuran asli tetap dipertahankan sebagai data eksperimen. Massa referensi ditentukan berdasarkan kondisi beban yang benar-benar diberikan pada load cell, bukan berdasarkan perkiraan dari nilai sensor.

## Preprocessing and Analysis

Pipeline analisis melakukan beberapa tahapan pengolahan data:

1. Validasi struktur dataset.
2. Pemeriksaan data numerik.
3. Pemeriksaan data tidak valid.
4. Deteksi outlier menggunakan metode IQR.
5. Perhitungan statistik deskriptif.
6. Analisis error terhadap massa referensi.
7. Evaluasi precision.
8. Evaluasi repeatability dalam kondisi pengukuran yang sama.
9. Analisis kalibrasi dan linearitas.
10. Koreksi hasil pengukuran secara offline.
11. Visualisasi hasil.

Pipeline utama:

```text
Raw Data
   ↓
Data Validation
   ↓
Outlier Screening
   ↓
Descriptive Statistics
   ↓
Error Analysis
   ↓
Precision
   ↓
Repeatability
   ↓
Calibration & Linearity
   ↓
Offline Correction
   ↓
Visualization
```

Data mentah tidak diubah secara langsung. Hasil pengolahan dan analisis disimpan sebagai file keluaran terpisah.

## Data Flow

```text
ESP8266 + HX711
       ↓
    Serial
       ↓
tools/record_serial.py
       ↓
Raw Acquisition Data
       ↓
tools/analyze_data.py
       ↓
Experiment Dataset
       ↓
analysis/analyze_experiment.py
       ↓
Performance Analysis
       ↓
Results
```

Pemilihan dan pelabelan dataset dilakukan berdasarkan kondisi eksperimen yang sebenarnya dilakukan. Nilai RAW sensor tidak digunakan untuk menebak massa referensi.

## Installation

Jalankan perintah berikut dari root repository:

```powershell
python -m pip install -r tools\requirements.txt
```

Dependency utama yang digunakan:

- `pyserial`
- `pandas`
- `numpy`
- `matplotlib`

## Usage

### 1. Rekam Data Serial

Jalankan recorder sebelum melakukan proses tare dan kalibrasi.

Karena satu port Serial hanya dapat digunakan oleh satu aplikasi pada satu waktu, perintah `z` dan `c` dikirim melalui terminal recorder, bukan melalui Arduino Serial Monitor.

```powershell
python tools\record_serial.py --port COM4
```

Parameter yang tersedia:

- `--port`
- `--baudrate`
- `--output`

Nilai default:

```text
port     : COM4
baudrate : 115200
output   : data/raw_data.csv
```

Recorder akan menunggu marker:

```text
[CALIBRATION_DONE]
```

Setelah marker muncul, setiap baris pengukuran akan direkam secara otomatis.

Tekan `Ctrl+C` untuk menghentikan proses perekaman.

### 2. Analisis Dasar

Untuk menjalankan inspeksi dasar:

```powershell
python tools\analyze_data.py
```

Atau menentukan file input secara langsung:

```powershell
python tools\analyze_data.py --input data\raw_data.csv
```

Kolom yang dianalisis dapat ditentukan menggunakan:

```powershell
--value-column
```

### 3. Analisis Eksperimen

Pipeline analisis utama dijalankan dari root repository:

```powershell
python -m analysis.analyze_experiment
```

Pipeline ini menghasilkan statistik, evaluasi error, precision, repeatability, kalibrasi, dan hasil koreksi.

Analisis Moving Average dijalankan sebagai tahap **data processing** pada raw dataset eksperimen:

```powershell
python -m analysis.moving_average
```

Untuk setiap beban referensi, ESP8266 + HX711 melakukan **satu akuisisi raw
data secara kontinu**. Contohnya, beban 100 g direkam sebagai 100 raw samples,
demikian pula untuk 200 g, 300 g, 400 g, dan 500 g. Raw dataset yang sama
kemudian digunakan untuk tiga kondisi pemrosesan; N=1, N=10, dan N=50 bukan
tiga sesi pengambilan data yang berbeda.

```text
Beban tetap
    ↓
HX711 + ESP8266
    ↓
Raw data acquisition
    ↓
Satu dataset raw
    ├── N=1  (raw/baseline, tanpa smoothing)
    ├── N=10 (moving average)
    └── N=50 (moving average)
    ↓
Perbandingan noise / stability / accuracy
```

`analysis/moving_average.py` menghitung moving average trailing dari seri
`mass_g` yang sama untuk setiap dataset:

$$
y_k = \frac{1}{N}\sum_{i=0}^{N-1} x_{k-i}
$$

`x` adalah pembacaan input dan `y` adalah output hasil pemrosesan. N=1
menghasilkan baseline tanpa smoothing. N=10 dan N=50 menggunakan window size
(N) masing-masing 10 dan 50 sampel. Perbandingan ini mengisolasi pengaruh
panjang window: kondisi eksperimen tetap sama, N dapat dibandingkan secara
fair, dan pengulangan akuisisi pada kondisi berbeda tidak menjadi confounding.

Pemrosesan menggunakan full-window (`min_periods=N`), tanpa mengisi awal seri
dengan partial window. Karena itu, moving average N=10 belum menghasilkan
output valid sampai tersedia 10 sampel, dan N=50 sampai tersedia 50 sampel.
Dari 100 raw samples, jumlah output valid adalah 100 untuk N=1, 91 untuk N=10,
dan 51 untuk N=50. Statistik MA hanya dihitung dari output valid setelah
warm-up. Pipeline menghasilkan tabel/grafik/laporan di `results/` tanpa
mengubah CSV sumber atau melakukan kalibrasi ulang.

Interpretasi hasil membedakan:

- **Noise analysis** — variasi/fluktuasi pada pembacaan saat beban tetap;
  moving average dapat mengurangi noise dan meningkatkan stability.
- **Calibration/accuracy analysis** — perbandingan hasil terhadap massa
  referensi, termasuk systematic bias dan metrik error seperti MAE/RMSE.

Moving average **bukan metode kalibrasi** dan tidak menghilangkan systematic
bias secara otomatis. Bias terhadap massa referensi tetap dievaluasi terpisah
dalam calibration/accuracy analysis. Dataset yang tersedia berisi kondisi
beban relatif stabil tanpa transisi beban yang jelas, sehingga response time
empiris tidak dihitung. Yang dapat dilaporkan hanya theoretical window
duration berdasarkan window size (N) dan sampling interval; ini bukan measured
response time.

Visualisasi dapat dibuat ulang secara mandiri dengan:

```powershell
python -m analysis.visualization
```

## Experimental Data

Eksperimen menggunakan lima massa referensi:

| Massa Referensi |
|---:|
| 100 g |
| 200 g |
| 300 g |
| 400 g |
| 500 g |

Data mentah tidak diubah selama proses analisis.

Setiap hasil pengolahan disimpan sebagai file terpisah sehingga data eksperimen asli tetap dapat digunakan kembali untuk audit dan analisis lanjutan.

## Analysis Results

Hasil audit menunjukkan:

- **141 data valid dari 141 data**
- **0 data tidak valid**
- **0 outlier berdasarkan IQR**
- Precision CV berada pada rentang **0.159–0.486%**

Hasil regresi linear:

```text
y = 0.870865x + 9.328387
```

dengan:

```text
Slope     = 0.870865
Intercept = 9.328387 g
R²        = 0.999960
```

Sebelum dilakukan koreksi kalibrasi, diperoleh:

```text
Bias              = -29.412 g
MAE               = 29.412 g
RMSE              = 34.630 g
Mean Error        = 8.644%
Maximum Error     = 11.200%
```

Hasil tersebut menunjukkan adanya kecenderungan sistematis hasil pengukuran berada di bawah massa referensi, sementara hubungan antara massa referensi dan hasil pengukuran tetap menunjukkan linearitas yang sangat tinggi.

## Calibration

Model kalibrasi yang diperoleh dari regresi linear adalah:

```text
y = 0.870865x + 9.328387
```

Dengan:

- `x` = massa referensi
- `y` = hasil pengukuran

Persamaan koreksi offline:

```text
x_corrected = (y - 9.328387) / 0.870865
```

Setelah koreksi diterapkan pada data yang digunakan untuk membentuk model kalibrasi, diperoleh:

```text
MAE       = 0.752 g
RMSE      = 0.893 g
Max Error = 0.399%
```

Hasil tersebut menunjukkan bahwa model koreksi dapat mengurangi systematic error pada dataset kalibrasi.

Namun, hasil setelah koreksi **belum merupakan validasi independen** karena model regresi dibentuk dan dievaluasi menggunakan data yang sama.

Oleh karena itu, nilai tersebut tidak digunakan sebagai klaim performa final alat.

## Visualization

Hasil visualisasi tersedia pada:

```text
results/figures/
```

### 1. Hubungan Massa Referensi dan Hasil Pengukuran

File:

```text
measurement_vs_reference.png
```

![Hubungan Massa Referensi dan Hasil Pengukuran](results/figures/measurement_vs_reference.png)

Grafik ini menunjukkan hubungan antara massa referensi dan hasil pengukuran load cell, termasuk garis ideal `y = x`.

### 2. Error Pengukuran terhadap Massa Referensi

File:

```text
measurement_error.png
```

![Error Pengukuran terhadap Massa Referensi](results/figures/measurement_error.png)

Grafik ini menunjukkan besarnya error pengukuran pada setiap massa referensi.

### 3. Perbandingan Hasil Sebelum dan Sesudah Kalibrasi

File:

```text
calibration_comparison.png
```

![Perbandingan Hasil Pengukuran Sebelum dan Sesudah Kalibrasi](results/figures/calibration_comparison.png)

Grafik ini membandingkan hasil pengukuran sebelum dan sesudah penerapan koreksi kalibrasi secara offline.

## Analysis Usage

Jalankan pipeline analisis dari root repository:

```powershell
python -m analysis.analyze_experiment
```

Visualisasi yang sudah tersimpan juga dapat dibuat ulang secara mandiri:

```powershell
python -m analysis.visualization
```

Pipeline menulis ringkasan audit, accuracy, hasil kalibrasi, dan perbandingan ke:

```text
results/tables/
```

Sedangkan grafik disimpan pada:

```text
results/figures/
```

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
│   └── raw_data_v2.csv
└── analysis/
    ├── __init__.py
    ├── accuracy.py
    ├── analyze_experiment.py
    ├── calibration.py
    ├── config.py
    ├── precision.py
    ├── preprocessing.py
    ├── repeatability.py
    ├── statistics.py
    ├── visualization.py
    ├── data/
    └── results/
        ├── figures/
        └── tables/
```

File hasil eksperimen dan analisis dibuat ketika pipeline dijalankan. File input tidak ditimpa selama proses analisis.

## Workflow Eksperimen

1. Hubungkan ESP8266, HX711, load cell, dan OLED sesuai wiring.
2. Jalankan `tools/record_serial.py`.
3. Lakukan proses tare dan kalibrasi melalui terminal recorder.
4. Tunggu firmware mencetak `[CALIBRATION_DONE]`.
5. Letakkan beban referensi pada load cell.
6. Biarkan sistem melakukan pembacaan dan perekaman data.
7. Ulangi pengukuran untuk setiap massa referensi.
8. Jalankan analisis dasar untuk memeriksa dataset.
9. Jalankan pipeline analisis eksperimen.
10. Periksa tabel hasil dan grafik sebelum melakukan interpretasi.

Kalibrasi awal dilakukan pada firmware. Analisis Python digunakan untuk mengevaluasi hasil pengukuran dan melakukan analisis kalibrasi secara offline.

## Results

Hasil analisis utama tersimpan dalam:

```text
results/tables/
```

Contoh keluaran:

```text
data_audit_summary.csv
calibration_results.csv
calibration_comparison.csv
```

Visualisasi tersimpan dalam:

```text
results/figures/
```

Contoh keluaran:

```text
measurement_vs_reference.png
measurement_error.png
calibration_comparison.png
```

## Next Step

Tahap berikutnya adalah mengumpulkan pengukuran baru setelah kalibrasi diterapkan.

Data post-calibration tersebut akan digunakan untuk mengevaluasi **accuracy, precision, dan repeatability secara independen** dari data yang digunakan untuk membentuk model kalibrasi.

Dengan demikian, hasil pengujian berikutnya dapat digunakan untuk menentukan apakah peningkatan performa yang terlihat pada koreksi offline juga dapat dipertahankan ketika sistem diuji menggunakan data baru.

## Anggota Kelompok

| Nama | NIM | Kelas | Rumpun Bidang Keahlian |
|---|---|---|---|
| Nur Faizah Fidaroaini | 23030224110 | Fisika B_2023 | Instrumentasi |
| Pinky Vastya Audy Marcheilla | 23030224123 | Fisika B_2023 | Instrumentasi |
| Maura Aqila Salsabila | 23030224004 | Fisika B_2023 | Instrumentasi |
| Liliana Sastrawati | 23030224107 | Fisika B_2023 | Instrumentasi |
| Galuh Kurnia Pratama | 23030224105 | Fisika B_2023 | Instrumentasi |

## Catatan Akhir

Proyek ini bukan hanya tentang rangkaian, data, kalibrasi, dan kode. Proyek ini juga menjadi salah satu catatan dari perjalanan kami sebagai satu kelompok, sekaligus salah satu karya terakhir yang kami selesaikan bersama sebelum melangkah menuju tahap berikutnya.

Setiap kabel yang terhubung, data yang dikumpulkan, kesalahan yang ditemukan, hingga hasil yang akhirnya diperbaiki menjadi bagian dari proses yang kami lalui bersama.

**Satu proyek terakhir sebelum lulus. Satu karya yang menjadi penanda bahwa kami pernah membangun, mencoba, gagal, memperbaiki, dan menyelesaikannya bersama.**

> **Proyeknya selesai. Perjalanannya tidak.**
