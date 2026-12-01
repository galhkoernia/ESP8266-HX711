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

Setelah eksperimen dilakukan, pengguna menentukan label dataset berdasarkan
kondisi yang benar-benar dipasang. Contoh untuk beban 1 kg:

```text
Eksperimen dengan beban 1 kg
    ↓
hasil acquisition terkalibrasi dari firmware
    ↓
dataset dipilih dan disiapkan untuk eksperimen 1 kg
    ↓
analysis/data/1kg/load_cell_data.csv
```

Langkah yang sama berlaku untuk 2 kg, 3 kg, 4 kg, dan 5 kg, dengan data
ditempatkan masing-masing ke `analysis/data/2kg/`,
`analysis/data/3kg/`, `analysis/data/4kg/`, atau `analysis/data/5kg/`.

Label berasal dari kondisi eksperimen, bukan dari nilai, rentang, atau mean
RAW. Kolom `mass_g` dalam CSV recorder sudah dihitung firmware; kolom `raw`
tetap berupa counts. File input untuk analisis lanjutan wajib memiliki kolom
`timestamp_ms,weight_g`. Tidak ada skrip di repository ini yang mengonversi
format CSV recorder ke format tersebut atau menyalin dan mengategorikan
dataset secara otomatis.

## 6. Advanced Analysis

`analysis/analyze_experiment.py` membaca
`analysis/data/<1kg..5kg>/load_cell_data.csv`. Script menggunakan daftar beban
tetap 1 sampai 5 kg dan tidak menerima argumen CLI. Setiap dataset harus ada
dan memiliki kolom `timestamp_ms` serta `weight_g`; baris yang tidak valid
diabaikan saat perhitungan.

Untuk setiap dataset, script menghitung durasi dan interval sampling, mean,
median, minimum, maksimum, range, standar deviasi, CV, jumlah/persentase nilai
negatif, serta error dan error relatif terhadap nilai referensi kategori.
Script menghasilkan data terolah, statistik, dan visualisasi. Untuk
perbandingan antar kategori, script membuat tabel CSV dan grafik pembacaan
rata-rata terhadap referensi, MAE, standar deviasi, dan error relatif.

## 7. Results

```text
analysis/data/
      ↓
analysis/analyze_experiment.py
      ↓
analysis/results/
      ↓
analysis/results/comparison/
```

Untuk tiap kategori, script menyimpan `processed_data.csv`,
`statistics.csv`, dan empat plot di `analysis/results/<kategori>/plots/`.
Perbandingan disimpan di `analysis/results/comparison/load_comparison.csv`
beserta empat plot PNG. Input eksperimen tidak ditimpa. Hasil ditulis ulang
pada lokasi output yang sama ketika analisis dijalankan kembali.

## 8. Separation of Responsibilities

| Component | Responsibility |
|---|---|
| ESP8266 firmware | Membaca HX711 dan mengirim pembacaan RAW/massa melalui Serial. |
| `tools/record_serial.py` | Acquisition: menunggu kalibrasi, parsing RAW/massa, timestamp, dan recording ke CSV. |
| `tools/analyze_data.py` | Inspeksi, validasi, dan statistik dasar yang dicetak ke terminal. |
| `analysis/data/1kg` ... `5kg` | Dataset eksperimen yang dipilih dan diberi label secara sadar oleh pengguna. |
| `analysis/analyze_experiment.py` | Analisis lanjutan dan perbandingan dataset eksperimen dalam format gram. |
| `analysis/results/` | CSV statistik/terolah dan plot yang dihasilkan analisis lanjutan. |
