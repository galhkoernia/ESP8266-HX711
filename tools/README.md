# Tools: akuisisi dan inspeksi dasar

Recorder menunggu marker kalibrasi dari firmware, lalu menyimpan pembacaan
massa yang sudah dihitung firmware. Tools tidak mengetahui beban yang
terpasang dan tidak mengategorikan data ke folder eksperimen.

## Instalasi

Dari root repository:

```powershell
python -m pip install -r tools\requirements.txt
```

Recorder membuka port serial secara eksklusif; gunakan terminal recorder untuk
mengirim `z` (tare) dan `c` (kalibrasi), bukan Arduino Serial Monitor.

## Rekam data serial

Dari root repository:

```powershell
python tools\record_serial.py --port COM4
```

Port default adalah `COM4`, baud rate default `115200`, dan output default
`data/raw_data.csv`. Port, baud rate, dan tujuan file dapat diatur:

```powershell
python tools\record_serial.py --port COM5 --baudrate 115200 --output data\session.csv
```

Recorder menunggu `[CALIBRATION_DONE]` sebelum menerima baris pengukuran
`ADC = ... counts | Massa = ... g`. Baris status dan pembacaan sebelum
kalibrasi diabaikan. Setelah marker diterima, setiap pembacaan valid langsung
ditambahkan dan di-flush ke CSV. File yang sudah ada tidak ditimpa dan harus
memiliki header yang cocok. Tekan `Ctrl+C` untuk berhenti.

Format CSV:

```csv
timestamp,raw,mass_g
2026-11-30T15:52:44.226+00:00,-1300.5,25.4
```

Timestamp dicatat oleh komputer dalam UTC. `raw` dan `mass_g` disalin dari
keluaran firmware; Python tidak menghitung ulang massa atau faktor kalibrasi.

## Inspeksi dan statistik dasar

```powershell
python tools\analyze_data.py
python tools\analyze_data.py --input data\session.csv
```

Analyzer melaporkan jumlah baris, pembacaan valid, nilai kosong/tidak valid,
rata-rata, minimum, maksimum, dan standar deviasi sampel. Kolom default adalah
`raw` untuk CSV recorder terbaru, dengan kompatibilitas untuk CSV lama yang
memiliki `raw_value` atau `weight_g`. Kolom lain dapat dipilih eksplisit
dengan `--value-column`.

## Dataset dan analisis eksperimen

Pemilihan eksperimen merupakan langkah manual. Salin atau siapkan dataset yang
memang telah dipilih ke folder yang sesuai di `analysis/data/`; tools tidak
memindahkan atau mengategorikan hasil akuisisi. Untuk kompatibilitas dengan
`analysis/analyze_experiment.py`, file eksperimen harus memakai format
`timestamp_ms,weight_g` dan nilai berat dalam gram yang sudah dikalibrasi.
Kolom `raw` pada CSV recorder tetap dalam counts, sedangkan `mass_g` berisi
massa terkalibrasi dari firmware. Tidak ada konverter otomatis dari format
recorder ke format dataset analisis.

Script analisis eksperimen, algoritma statistik, dan lokasi output
`analysis/results/` tidak diubah oleh tools ini.
