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

## 8. Separation of Responsibilities

| Component | Responsibility |
|---|---|
| ESP8266 firmware | Membaca HX711 dan mengirim pembacaan RAW/massa melalui Serial. |
| `tools/record_serial.py` | Acquisition: menunggu kalibrasi, parsing RAW/massa, timestamp, dan recording ke CSV. |
| `tools/analyze_data.py` | Inspeksi, validasi, dan statistik dasar yang dicetak ke terminal. |
| `analysis/data/beban_1` ... `beban_3` | Wadah dataset berurutan; nama tidak menyatakan massa. |
| `analysis/clean_data.py` | Validasi, session detection, steady-state/outlier flags, processed data, dan diagnostik. |
| `analysis/analyze_experiment.py` | Statistik sebelum/sesudah cleaning dan perbandingan tanpa massa referensi. |
| `analysis/results/` | CSV statistik/terolah dan plot yang dihasilkan analisis lanjutan. |
