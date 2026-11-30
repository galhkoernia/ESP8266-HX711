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

Jalankan firmware ESP8266 yang membaca HX711. Firmware saat ini mengirim
pembacaan RAW melalui Serial pada 115200 baud dan juga dapat mengirim pesan
status. Pastikan baris RAW terlihat, misalnya `RAW = -7073.8`.

Firmware menggunakan OLED SSD1306 128 × 64 pada alamat `0x3C`. OLED tidak
diperlukan untuk parsing data oleh Python; recorder menggunakan keluaran
Serial. Repository tidak menyediakan command build/upload firmware khusus.

## Serial Acquisition

Dari root repository, jalankan recorder dengan port yang benar:

```powershell
python tools\record_serial.py --port COM4
```

Opsi yang tersedia: `--port`, `--baudrate`, dan `--output`. Default-nya
`COM4`, `115200`, dan `data/raw_data.csv`. Tekan `Ctrl+C` untuk menghentikan
rekaman. Recorder hanya menyimpan baris `RAW = <angka>`; pesan lain diabaikan.
CSV netral menggunakan header:

```csv
timestamp,raw_value,sample_index,session_id
```

Recorder menambahkan data ke file yang sesuai header tersebut. Ia tidak
menghapus isi lama dan tidak menambahkan kolom kategori beban.

## Raw Data Validation

Periksa file rekaman dengan analyzer dasar:

```powershell
python tools\analyze_data.py
```

Untuk memilih file atau kolom lain, gunakan argumen yang tersedia:

```powershell
python tools\analyze_data.py --input data\raw_data.csv --value-column raw_value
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
eksperimen 1 kg. Ulangi prinsip yang sama untuk beban lain. Jangan menaruh CSV
RAW langsung sebagai dataset lanjutan dengan asumsi nilainya sudah gram:
analisis eksperimen mewajibkan `timestamp_ms,weight_g`, sedangkan recorder RAW
menghasilkan `timestamp,raw_value,sample_index,session_id`. Repository belum
menyediakan konverter atau prosedur kalibrasi otomatis di antara kedua format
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
  dengan perangkat dan tutup Serial Monitor atau aplikasi lain yang memakai
  port tersebut.
- **Data RAW tidak muncul:** pastikan firmware berjalan dan mengeluarkan baris
  `RAW = <angka>`; pesan status saja tidak direkam.
- **Format data RAW tidak valid:** recorder mengabaikan baris yang bukan format
  `RAW = <angka>` dan menampilkan warning untuk nilai RAW yang tidak numerik
  atau non-finite.
- **Header CSV output tidak cocok:** gunakan file output baru atau pilih file
  yang header-nya `timestamp,raw_value,sample_index,session_id`; recorder
  menolak header lain untuk melindungi data yang ada.
- **File dataset tidak ditemukan:** pastikan kelima berkas
  `analysis/data/<kategori>/load_cell_data.csv` tersedia; analisis memproses
  semua kategori dari 1kg hingga 5kg.
- **Format kolom analisis tidak sesuai:** dataset eksperimen harus berisi
  kolom `timestamp_ms` dan `weight_g`; nilai berat harus dalam gram.
- **Dependency belum terpasang:** install dependency dengan
  `python -m pip install -r tools\requirements.txt`.
