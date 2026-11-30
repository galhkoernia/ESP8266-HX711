# ESP8266 HX711 Load Cell — Serial CSV Logger

ESP8266 NodeMCU, HX711, beam load cell, dan OLED. Data pengukuran dikirim melalui USB Serial dalam format CSV dan direkam oleh Python.

## Struktur

```text
esp8266_hx711_csv_project/
├── firmware/
│   └── esp8266_hx711_oled/
│       └── esp8266_hx711_oled.ino
├── tools/
│   ├── record_serial.py
│   ├── analyze_data.py
│   └── requirements.txt
├── data/
│   ├── load_cell_data.csv
│   └── .gitkeep
└── README.md
```

## Wiring

### OLED → ESP8266

| OLED | ESP8266 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | D2 / GPIO4 |
| SCL | D1 / GPIO5 |

### HX711 → ESP8266

| HX711 | ESP8266 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| DOUT/DT | D6 / GPIO12 |
| SCK/CLK | D5 / GPIO14 |

Hubungkan load cell ke terminal E+, E-, A+, dan A- HX711. Verifikasi warna kabel dengan datasheet load cell karena warna kabel tidak universal.

## 1. Upload firmware

Buka `firmware/esp8266_hx711_oled/esp8266_hx711_oled.ino` dan atur `REFERENCE_WEIGHT_GRAM` sesuai massa referensi yang digunakan. Firmware melakukan tare, kalibrasi, menampilkan hasil pada OLED, dan mengirim data dalam format `timestamp_ms,weight_g`.

## 2. Siapkan Python

Dari folder `tools`, install dependency:

```bash
pip install -r requirements.txt
```

## 3. Tentukan COM port

Di `tools/record_serial.py`, ubah `PORT = "COM4"` sesuai COM port ESP8266. Tutup Arduino Serial Monitor sebelum menjalankan recorder.

## 4. Jalankan recorder

Dari folder `tools`:

```bash
python record_serial.py
```

Setelah firmware mengirim marker `CSV_START`, data direkam ke `data/load_cell_data.csv` dengan format berikut:

```csv
timestamp_ms,weight_g
12500,99.83
13000,100.12
13500,99.94
14000,100.05
```

Tekan `Ctrl+C` untuk menghentikan recording. CSV mentah disimpan dan tidak ditimpa oleh proses analisis.

## 5. Analyze Measurement Data

Setelah recording selesai, dari folder `tools` jalankan:

```bash
python analyze_data.py
```

Script membaca `data/load_cell_data.csv` relatif terhadap lokasi script. Nilai `REFERENCE_WEIGHT` di `analyze_data.py` harus disesuaikan dengan massa referensi aktual eksperimen. Data bukan numerik diabaikan dalam dataframe analisis, tetapi file CSV asli tidak diubah. Semua nilai numerik, termasuk nilai negatif, tetap masuk statistik; tidak ada filtering atau penghapusan outlier.

Analyzer menghitung:

- jumlah data mentah dan jumlah data valid;
- rata-rata, minimum, maksimum, dan standar deviasi sampel;
- jumlah serta persentase data negatif;
- error absolut dan error relatif terhadap massa referensi.

## Pipeline

```text
Load Cell
    ↓
HX711
    ↓
ESP8266
    ↓
USB Serial
    ↓
record_serial.py
    ↓
load_cell_data.csv
    ↓
analyze_data.py
    ↓
Statistical Analysis
    ├── Mean
    ├── Minimum / Maximum
    ├── Standard Deviation
    ├── Error terhadap Reference
    └── Negative Data Analysis
```

## Catatan kalibrasi

Calibration factor dihitung berdasarkan massa referensi dan pembacaan tare. Gunakan massa yang diketahui dengan baik dan pasang load cell secara mekanis seperti kondisi pengukuran sebenarnya.
