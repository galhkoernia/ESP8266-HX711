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
pengukuran setelah marker. Python tidak melakukan kalibrasi atau menghitung
ulang massa.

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

Dataset eksperimen ditempatkan secara sadar oleh pengguna di folder
`analysis/data/`:

```text
analysis/
├── data/
│   ├── 1kg/
│   ├── 2kg/
│   ├── 3kg/
│   ├── 4kg/
│   └── 5kg/
└── results/
    ├── 1kg/
    ├── 2kg/
    ├── 3kg/
    ├── 4kg/
    ├── 5kg/
    └── comparison/
```

Nama folder menyatakan kondisi eksperimen aktual yang dipilih pengguna.
Acquisition tools tidak menentukan label 1kg, 2kg, dan seterusnya dari nilai
RAW. Saat ini `analyze_experiment.py` mengharapkan file
`analysis/data/<label>/load_cell_data.csv` dengan kolom `timestamp_ms,weight_g`;
`weight_g` harus sudah berisi nilai berat dalam gram. Tidak ada tool di
repository ini yang mengonversi CSV RAW menjadi format tersebut.

## Advanced Analysis

`analysis/analyze_experiment.py` membaca dataset untuk kelima label `1kg`
sampai `5kg`. Untuk setiap dataset, script menghitung mean, median, minimum,
maksimum, range, standar deviasi, coefficient of variation (CV), jumlah
pembacaan negatif, interval sampling, serta error absolut dan relatif terhadap
nilai referensi label tersebut. Script juga membuat grafik pengukuran terhadap
waktu, distribusi, error terhadap waktu, dan boxplot. Perbandingan antar label
mencakup mean pengukuran vs referensi, mean absolute error, standar deviasi,
dan error relatif.

Script tidak menyediakan argumen CLI; semua lima file input harus sudah ada
dengan format yang sesuai sebelum dijalankan. Perhitungan ini tidak mengubah
file dataset sumber.

## Data Flow

```text
ESP8266 + HX711
       ↓
     Serial
       ↓
tools/record_serial.py
       ↓
Raw acquisition data (data/raw_data.csv)
       ↓
tools/analyze_data.py (inspeksi/statistik dasar opsional)
       ↓
Pemilihan dataset berdasarkan kondisi eksperimen
       ↓
analysis/data/1kg ... analysis/data/5kg
       ↓
analysis/analyze_experiment.py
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
mencetak statistik ke terminal.

### 3. Analisis eksperimen

Setelah kelima file dataset eksperimen tersedia, jalankan:

```powershell
python analysis\analyze_experiment.py
```

Script ini tidak memiliki argument parser. Ia membaca seluruh dataset 1kg
sampai 5kg dan berhenti dengan error jika file atau kolom wajib tidak tersedia.

## Output

Recorder menambahkan baris ke CSV pengukuran dengan format:

```csv
timestamp,raw,mass_g
2026-11-30T15:52:44.226+00:00,-1300.5,25.4
```

Timestamp adalah waktu UTC dari komputer. Data baru hanya direkam setelah
`[CALIBRATION_DONE]` dan CSV yang sudah ada hanya dapat ditambahkan jika
header-nya cocok. `analyze_data.py` tidak menyimpan output file.

Untuk setiap label eksperimen, advanced analysis menghasilkan
`processed_data.csv`, `statistics.csv`, dan empat gambar di
`analysis/results/<label>/plots/`. Perbandingan disimpan sebagai
`analysis/results/comparison/load_comparison.csv` dan empat gambar PNG.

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
│   └── raw_data.csv             # dibuat saat recording
└── analysis/
    ├── analyze_experiment.py
    ├── data/
    │   ├── 1kg/
    │   ├── 2kg/
    │   ├── 3kg/
    │   ├── 4kg/
    │   └── 5kg/
    └── results/
        ├── 1kg/
        ├── 2kg/
        ├── 3kg/
        ├── 4kg/
        ├── 5kg/
        └── comparison/
```

`raw_data.csv` dan file hasil eksperimen/analisis dibuat atau diisi saat
digunakan; folder kategori bukan tujuan otomatis recorder.

## Workflow Eksperimen

1. Jalankan `tools/record_serial.py` sebelum tare dan kirim `z` lalu `c`
   melalui terminal recorder.
2. Setelah firmware mencetak `[CALIBRATION_DONE]`, pengukuran tersimpan
   otomatis ke CSV.
3. Jalankan inspeksi dasar untuk memeriksa pembacaan.
4. Berdasarkan kondisi eksperimen yang dilakukan, siapkan dataset yang sesuai
   di folder kategori. Dataset lanjutan harus menggunakan format
   `timestamp_ms,weight_g` dan nilai gram yang sudah dikalibrasi.
5. Pastikan dataset tersedia untuk semua kategori 1kg–5kg.
6. Jalankan advanced analysis dan periksa output di `analysis/results/`.

Kalibrasi massa tetap dilakukan firmware. CSV recorder berformat
`timestamp,raw,mass_g`; dataset analisis lanjutan tetap memerlukan
`timestamp_ms,weight_g`. Detail alur dan batas tiap tahap ada di
[docs/DATA_PIPELINE.md](docs/DATA_PIPELINE.md) dan
[docs/EXPERIMENT_WORKFLOW.md](docs/EXPERIMENT_WORKFLOW.md).
