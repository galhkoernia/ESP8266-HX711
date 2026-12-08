# Data Pipeline

## 1. Purpose

Pipeline memisahkan pembacaan sensor, pemeriksaan dasar, pemilihan dataset
eksperimen, dan analisis lanjutan. Pemisahan ini menjaga agar angka RAW tidak
dianggap sebagai identitas atau satuan beban.

## 2. Acquisition Layer

Firmware pada ESP8266 NodeMCU membaca HX711 yang terhubung ke load cell.
Setelah kalibrasi berhasil, firmware mengirim marker `[CALIBRATION_DONE]`,
lalu pengukuran melalui Serial pada 115200 baud, dengan baris seperti:

```text
ADC = -1300.5 counts | Massa = 25.4 g
```

Serial juga memuat pesan status dan hasil tare/kalibrasi. Recorder mengabaikan
semuanya sampai marker, lalu hanya memproses baris pengukuran yang lengkap.
Massa tidak dihitung ulang oleh Python.

## 3. Recording Layer

`tools/record_serial.py` membuka port Serial (default `COM4`), menunggu marker
kalibrasi, mem-parsing nilai RAW dan massa, mencatat waktu UTC komputer, lalu
menambahkan baris ke CSV. Perintah `z` dan `c` dapat diketik di terminal
recorder dan diteruskan ke firmware. Output default `data/raw_data.csv`; opsi
CLI yang tersedia adalah
`--port`, `--baudrate`, dan `--output`.

Format aktual CSV:

```csv
timestamp,raw,mass_g
2026-11-30T15:52:44.226+00:00,-1300.5,25.4
```

Recorder membuat direktori output jika diperlukan dan membuka file dalam mode
append. Setiap baris langsung di-flush. Jika file sudah berisi data, header
harus sama dengan `timestamp,raw,mass_g`; file dengan header lain ditolak agar
data lama tidak tertimpa atau tercampur.

## 4. Basic Processing

`tools/analyze_data.py` membaca CSV, memilih `raw` secara default (atau
`raw_value`/`weight_g` untuk kompatibilitas CSV lama), dan memvalidasi nilai
numerik finite. Opsi `--input` memilih file dan `--value-column` memilih kolom.

Ringkasan dicetak ke terminal: jumlah baris, jumlah nilai numerik valid,
jumlah kosong, jumlah tidak valid, mean, minimum, maksimum, dan standar
deviasi sampel. Nilai kosong atau bukan numerik tidak dimasukkan ke statistik.
Script ini tidak menyimpan output baru, mengonversi satuan, atau menghitung
error terhadap massa referensi.

Contoh:

```powershell
python tools\analyze_data.py --input data\raw_data.csv
```

## 5. Experiment Dataset

Analisis membaca tiga wadah dataset netral:

```text
analysis/data/
├── beban_1/load_cell_data.csv
├── beban_2/load_cell_data.csv
└── beban_3/load_cell_data.csv
```

Setiap file berisi `timestamp_ms`, `weight_g`, dan `raw` bila tersedia.
`beban_1` sampai `beban_3` hanya ID/urutan dataset, bukan label massa. Untuk
kompatibilitas dengan data yang sudah ada, jika folder netral belum tersedia,
skrip memakai `analysis/data/1kg`, `2kg`, dan `3kg` sebagai sumber urutan
tersebut. Nama folder lama tidak dipakai sebagai nilai referensi atau target.
Sumber dibaca saja dan tidak dipindahkan/ditimpa.

## 6. Cleaning and Steady-State Selection

`analysis/clean_data.py` memvalidasi timestamp/berat finite, mengurutkan
timestamp, membuang timestamp duplikat, lalu membagi sesi saat gap melebihi
nilai terbesar dari 30 detik atau 10 kali interval sampling median.

Untuk tiap sesi, detektor memakai rolling window berpusat 15 sampel dan
menghitung mean, median, standard deviation, MAD, perubahan absolut antar
sampel, dan perubahan rolling median ant-window. Noise floor dihitung dari
persentil ke-20 perubahan absolut dalam sesi. Sinyal ditandai stabil jika
dispersion di bawah empat kali noise floor, perubahan antar-sampel di bawah
tiga kali noise floor per interval, dan perubahan rolling median di bawah
delapan kali noise floor dibagi akar ukuran window. Run yang memenuhi syarat
harus berlangsung sekurangnya 10 detik. Angka ini menguji kestabilan relatif
sinyal, tidak memakai massa referensi.

Hampel-style outlier flag menggunakan median/MAD lokal dan ambang 8 skala
robust; outlier tidak dihapus dari file diagnostik dan secara default tidak
masuk subset final. Gunakan `--keep-outliers` untuk menyertakannya. Tidak ada
nilai `weight_g` yang diganti atau dihaluskan.

## 7. Statistical Analysis and Results

`analysis/analyze_experiment.py` menjalankan cleaning dan menghitung statistik
sebelum pemilihan (valid/unik) serta setelah pemilihan steady-state: mean,
median, minimum, maksimum, range, standar deviasi, CV, interval sampling,
frekuensi sampling, dan jumlah data. Tidak ada nilai referensi yang
disimpulkan dari nama folder, sehingga tidak ada MAE/error absolut/relatif.

Setiap folder `analysis/results/beban_<n>/` berisi:

- `processed_data.csv`: semua baris valid unik dengan kolom diagnostik dan
  nilai sensor asli;
- `cleaning_summary.csv` dan `statistics.csv`: hitungan raw, invalid,
  duplicate, outlier, transient, steady-state, final serta statistik sebelum
  dan sesudah pemilihan;
- `session_summary.csv` dan `selected_segments.csv`: sesi/segmen, timestamp,
  durasi, jumlah baris, serta ringkasan sinyal;
- `plots/`: raw weight/time, mask steady-state, selected data/time, rolling
  standard deviation, histogram, dan boxplot.

`analysis/results/comparison/load_comparison.csv` dan grafik perbandingan
menyajikan statistik dataset tanpa interpretasi massa.

## 7. Results

```text
analysis/data/beban_1 ... beban_3
      ↓
analysis/clean_data.py
      ↓
analysis/analyze_experiment.py
      ↓
analysis/results/
      ↓
analysis/results/comparison/
```

Hanya output `beban_1`, `beban_2`, `beban_3`, dan `comparison` yang dibuat
atau diperbarui. Input eksperimen tidak ditimpa. Hasil ditulis ulang pada
lokasi output yang sama ketika analisis dijalankan kembali.

## 8. Moving Average Analysis

Analisis Moving Average merupakan tahap terpisah dari regresi dan koreksi
kalibrasi. Jalankan dari root repository:

```powershell
python -m analysis.moving_average
```

### Acquisition dan dataset yang digunakan

Untuk setiap beban referensi, ESP8266 + HX711 melakukan **satu kali akuisisi
raw data secara kontinu**. Sebagai contoh, beban 100 g menghasilkan 100 raw
samples; proses yang sama dilakukan pada 200 g, 300 g, 400 g, dan 500 g.
Pipeline membaca `data/raw/100gram.csv` hingga `500gram.csv` sebagai dataset
per beban dan tidak mengubah file sumber.

N=1, N=10, dan N=50 bukan tiga sesi pengambilan data yang berbeda. Pada setiap
beban, seri input `mass_g` yang sama diproses menjadi tiga kondisi:

```text
Beban tetap
    ↓
HX711 + ESP8266
    ↓
Raw data acquisition
    ↓
Satu dataset raw
    ├── N=1
    ├── N=10
    └── N=50
    ↓
Perbandingan noise / stability / accuracy
```

Menggunakan satu raw dataset menjaga kondisi eksperimen tetap sama, memberi
perbandingan N yang fair, menghindari confounding akibat pengulangan pada
kondisi berbeda, dan membuat efek panjang window moving average lebih langsung
diamati. Implementasi menghitung ketiga seri dari nilai `mass_g` dalam
dataset yang sama:

$$
y_k = \frac{1}{N}\sum_{i=0}^{N-1} x_{k-i}, \qquad i=0,\ldots,N-1
$$

`x` adalah pembacaan input dan `y` adalah output. N=1 adalah raw/baseline tanpa
smoothing; N=10 dan N=50 menerapkan moving average dengan window size (N)
sesuai jumlah sampel.

### Full-window dan warm-up

Perhitungan menggunakan window trailing dengan `min_periods=N` (full-window).
Output sebelum window penuh adalah NaN, bukan rata-rata partial window.
Dengan demikian, N=10 belum menghasilkan output valid sampai 10 sampel
tersedia; N=50 belum menghasilkan output valid sampai 50 sampel tersedia.
Untuk 100 raw samples, N=1 menghasilkan 100 output, N=10 menghasilkan 91
output valid, dan N=50 menghasilkan 51 output valid. Statistik moving average
utama hanya memakai output valid setelah warm-up.

### Visual explanation dan evaluasi kuantitatif

`results/figures/moving_average_filter_comparison.png` menggunakan raw dataset
100 g yang sama untuk memperlihatkan raw/N=1, raw bersama MA N=10 dan N=50,
serta perbandingan ketiga keluaran. N=1 adalah baseline/raw, N=10 menunjukkan
moderate smoothing, dan N=50 menunjukkan stronger smoothing. Kurva MA hanya
ditampilkan ketika full window sudah tersedia, sehingga panjang kurva validnya
berbeda sesuai N.

Figure ini adalah visual explanation efek window, bukan klaim bahwa N yang
lebih besar selalu lebih baik. Trade-off-nya: N semakin besar → smoothing
semakin kuat → noise berkurang → respons terhadap perubahan sinyal menjadi
lebih lambat. Dataset beban relatif konstan ini tidak menunjukkan load
transition yang jelas, jadi response time empiris tidak diklaim dari figure.
Evaluasi kuantitatif tetap menggunakan `noise_sd_vs_N.png`,
`noise_rms_vs_N.png`, dan `accuracy_vs_N.png`; figure komparatif tidak
menggantikan tabel atau analisis tersebut.

### Noise, calibration, dan accuracy

Analisis membedakan empat hal:

- **Data acquisition**: pengambilan raw data dari HX711 melalui ESP8266.
- **Data processing**: penerapan moving average N=1/10/50 pada raw dataset
  yang sama.
- **Noise analysis**: evaluasi variasi/fluktuasi pembacaan pada beban tetap;
  moving average dapat mengurangi noise atau meningkatkan stability.
- **Calibration/accuracy analysis**: perbandingan hasil pengukuran dengan
  massa referensi, termasuk systematic bias.

Moving average bukan metode kalibrasi. Smoothing dapat mengurangi fluktuasi,
tetapi systematic bias terhadap massa referensi tetap harus dinilai terpisah
melalui calibration/accuracy analysis. Pipeline melaporkan bias, MAE, dan
RMSE terhadap nominal tanpa mengkalibrasi ulang `mass_g`.

Audit memeriksa kolom wajib, nilai massa/timestamp, jumlah baris, urutan dan
timestamp duplikat, interval sampling, serta kecocokan nominal dengan nama
file. Masalah dilaporkan sebagai warning; timestamp valid diurutkan dan
duplikat tetap dipertahankan. Nilai massa yang tidak valid tidak dimasukkan
ke perhitungan dan jumlahnya dilaporkan.

`rms_noise_g` adalah RMS deviasi seri terhadap mean-nya, sedangkan bias, MAE,
RMSE, dan error maksimum dihitung terhadap massa nominal. `std_g` memakai
sample standard deviation (`ddof=1`); CV adalah `std_g / abs(mean_g) * 100`.

Karena setiap CSV merekam beban nominal yang relatif konstan tanpa transisi
beban yang jelas, response time/settling time empiris tidak dapat dihitung dari
data tersebut. Laporan hanya menyajikan theoretical moving average window
duration (`N × sampling interval rata-rata`), bukan measured response time.
`all_extended_labeled.csv`, bila tersedia di dalam `data/` dan memiliki kolom
`source`, `nominal_g`, serta `mass_g`, digunakan hanya untuk tabel tambahan
original/extended; hasil itu tidak menggantikan perbandingan utama.

Output tambahan disimpan terpisah dari input:

```text
results/
├── tables/
│   ├── moving_average_summary.csv
│   ├── moving_average_by_mass.csv
│   ├── noise_comparison.csv
│   ├── accuracy_comparison.csv
│   ├── moving_average_data_audit.csv
│   └── moving_average_window_comparison.csv
├── figures/
│   ├── mass_vs_time_<nominal>g.png
│   ├── mass_vs_time_all_masses.png
│   ├── noise_sd_vs_N.png
│   ├── noise_rms_vs_N.png
│   ├── accuracy_vs_N.png
│   └── moving_average_filter_comparison.png
└── reports/
    └── moving_average_report.txt
```

## 9. Separation of Responsibilities

| Component | Responsibility |
|---|---|
| ESP8266 firmware | Membaca HX711 dan mengirim pembacaan RAW/massa melalui Serial. |
| `tools/record_serial.py` | Acquisition: menunggu kalibrasi, parsing RAW/massa, timestamp, dan recording ke CSV. |
| `tools/analyze_data.py` | Inspeksi, validasi, dan statistik dasar yang dicetak ke terminal. |
| `analysis/data/beban_1` ... `beban_3` | Wadah dataset berurutan; nama tidak menyatakan massa. |
| `analysis/clean_data.py` | Validasi, session detection, steady-state/outlier flags, processed data, dan diagnostik. |
| `analysis/analyze_experiment.py` | Statistik sebelum/sesudah cleaning dan perbandingan tanpa massa referensi. |
| `analysis/moving_average.py` | Perbandingan raw/N=1, MA10, dan MA50 terhadap noise, stabilitas, error referensi, dan batas analisis respons. |
| `analysis/results/` | CSV statistik/terolah dan plot yang dihasilkan analisis lanjutan. |
