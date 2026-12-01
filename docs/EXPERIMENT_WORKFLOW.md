# Experiment Workflow

Dokumen ini menjelaskan penggunaan dari persiapan alat sampai pemeriksaan
hasil. Pipeline memisahkan acquisition RAW, dataset eksperimen yang dipilih
manual, dan advanced analysis. Acquisition tools tidak menetapkan kelas beban.

## Preparation

- ESP8266 NodeMCU, HX711, load cell, serta kabel yang sesuai.
- Firmware yang tersedia di `firmware/esp8266_hx711_oled/`.
- Python dengan dependency dari `tools/requirements.txt`.
- Port Serial ESP8266; tutup aplikasi Serial lain yang sedang memakainya.

Install dependency dari root repository:

```powershell
python -m pip install -r tools\requirements.txt
```

## Firmware

Jalankan firmware ESP8266 yang membaca HX711. Setelah kalibrasi berhasil,
firmware mencetak `[CALIBRATION_DONE]` dan baris pengukuran seperti
`ADC = -1300.5 counts | Massa = 25.4 g`.

Firmware menggunakan OLED SSD1306 128 × 64 pada alamat `0x3C`. OLED tidak
diperlukan untuk parsing data oleh Python; recorder menggunakan keluaran
Serial. Repository tidak menyediakan command build/upload firmware khusus.

## Serial Acquisition

Dari root repository, jalankan recorder sebelum melakukan tare. Karena
recorder membuka port serial, gunakan terminal recorder (bukan Arduino Serial
Monitor) untuk mengirim `z` dan `c` dengan mengetikkannya lalu menekan Enter:

```powershell
python tools\record_serial.py --port COM4
```

Opsi yang tersedia: `--port`, `--baudrate`, dan `--output`. Default-nya
`COM4`, `115200`, dan `data/raw_data.csv`. Recorder menunggu marker kalibrasi
dan mengabaikan keluaran serial lain. Setelah itu setiap pengukuran valid
langsung ditulis dan di-flush ke CSV. Tekan `Ctrl+C` untuk menghentikan
rekaman. Format CSV:

```csv
timestamp,raw,mass_g
```

Recorder menambahkan data ke file yang sesuai header tersebut dan tidak
menghapus isi lama atau menambahkan kolom kategori beban.

## Raw Data Validation

Periksa file rekaman dengan analyzer dasar:

```powershell
python tools\analyze_data.py
```

Untuk memilih file atau kolom lain, gunakan argumen yang tersedia:

```powershell
python tools\analyze_data.py --input data\raw_data.csv --value-column raw
```

Output terminal menunjukkan jumlah baris, nilai numerik valid, nilai kosong
dan tidak valid, mean, minimum, maksimum, serta standar deviasi sampel.
Nilai non-finite atau non-numerik tidak dimasukkan ke statistik. Analyzer
tidak menyimpulkan satuan atau kategori beban.

## Dataset Selection

Tentukan label dari catatan kondisi eksperimen, bukan dari nilai RAW. Dataset
untuk setiap kondisi disiapkan manual pada lokasi berikut:

```text
analysis/data/1kg/load_cell_data.csv
analysis/data/2kg/load_cell_data.csv
analysis/data/3kg/load_cell_data.csv
analysis/data/4kg/load_cell_data.csv
analysis/data/5kg/load_cell_data.csv
```

Label 1kg, misalnya, hanya digunakan untuk data yang memang direkam saat
eksperimen 1 kg. Ulangi prinsip yang sama untuk beban lain. Nilai `mass_g`
pada CSV recorder sudah dikalibrasi oleh firmware, tetapi dataset lanjutan
mewajibkan format `timestamp_ms,weight_g`, sedangkan recorder menghasilkan
`timestamp,raw,mass_g`. Repository belum menyediakan konverter antarformat
tersebut.

## Analysis

`analysis/analyze_experiment.py` tidak menggunakan opsi CLI. Dari root
repository jalankan:

```powershell
python analysis\analyze_experiment.py
```

Script memproses seluruh kategori 1kg sampai 5kg. Karena itu, siapkan semua
lima file input terlebih dahulu. Jika salah satu file tidak ditemukan atau
kolom wajib tidak ada, script melaporkan error dan tidak menyelesaikan seluruh
analisis.

Analisis meliputi statistik pembacaan, error terhadap referensi kategori,
interval sampling, dan plot yang dihasilkan oleh script. Nilai referensi
diambil dari nomor kategori di kode, sehingga input perlu benar-benar sesuai
dengan kondisi eksperimen dan format gram.

## Results

Hasil disimpan di:

```text
analysis/results/1kg/
analysis/results/2kg/
analysis/results/3kg/
analysis/results/4kg/
analysis/results/5kg/
analysis/results/comparison/
```

Tiap folder kategori berisi `processed_data.csv`, `statistics.csv`, dan
`plots/` dengan gambar pengukuran terhadap waktu, distribusi, error terhadap
waktu, serta boxplot. Folder comparison berisi `load_comparison.csv` dan
grafik pembandingan. Analisis menulis hasil pada lokasi tersebut ketika
dijalankan; data input di `analysis/data/` tidak ditimpa.

## Troubleshooting

- **Serial tidak terbaca / port tidak bisa dibuka:** pastikan `--port` cocok
  dengan perangkat dan tutup aplikasi lain yang memakai port tersebut.
- **Data tidak muncul:** pastikan firmware mencetak `[CALIBRATION_DONE]`
  setelah kalibrasi, lalu mengirim baris
  `ADC = ... counts | Massa = ... g`.
- **Baris serial tidak valid:** recorder mengabaikan pesan status dan baris
  yang tidak cocok dengan format pengukuran firmware.
- **Header CSV output tidak cocok:** gunakan file output baru atau pilih file
  yang header-nya `timestamp,raw,mass_g`; recorder
  menolak header lain untuk melindungi data yang ada.
- **File dataset tidak ditemukan:** pastikan kelima berkas
  `analysis/data/<kategori>/load_cell_data.csv` tersedia; analisis memproses
  semua kategori dari 1kg hingga 5kg.
- **Format kolom analisis tidak sesuai:** dataset eksperimen harus berisi
  kolom `timestamp_ms` dan `weight_g`; nilai berat harus dalam gram.
- **Dependency belum terpasang:** install dependency dengan
  `python -m pip install -r tools\requirements.txt`.
