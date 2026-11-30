# Tools: akuisisi dan inspeksi dasar

Tools hanya membaca serta menyimpan nilai sensor yang dikirim firmware sebagai
`RAW = <angka>`. Tools tidak mengetahui beban yang terpasang dan tidak
mengategorikan data ke folder `1kg`, `2kg`, atau kategori beban lain.

## Instalasi

Dari root repository:

```powershell
python -m pip install -r tools\requirements.txt
```

Tutup Arduino Serial Monitor sebelum membuka port serial dengan recorder.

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

Recorder mengenali baris `RAW = <angka>`, mengabaikan pesan serial lain, dan
menambahkan baris ke file netral (tanpa menimpa data yang sudah ada). File yang
sudah ada harus memiliki header yang cocok. Tekan `Ctrl+C` untuk berhenti.

Format CSV:

```csv
timestamp,raw_value,sample_index,session_id
2026-11-30T15:52:44.226+00:00,-625.2,1,7b665558-a280-40e8-92e1-557caef92400
2026-11-30T15:52:45.226+00:00,-993.0,2,7b665558-a280-40e8-92e1-557caef92400
```

Timestamp dicatat oleh komputer dalam UTC. `sample_index` dimulai dari 1 untuk
setiap proses recorder dan `session_id` membedakan proses perekaman. Nilai
negatif tetap disimpan apa adanya.

## Inspeksi dan statistik dasar

```powershell
python tools\analyze_data.py
python tools\analyze_data.py --input data\session.csv
```

Analyzer melaporkan jumlah baris, pembacaan valid, nilai kosong/tidak valid,
rata-rata, minimum, maksimum, dan standar deviasi sampel. Statistik hanya
merangkum nilai pada kolom `raw_value`; tidak menyimpulkan massa atau kategori
beban. Untuk memeriksa CSV lama dengan kolom `weight_g`, analyzer mendukung
kolom tersebut sebagai fallback kompatibilitas, tanpa membandingkannya dengan
referensi beban. Kolom lain dapat dipilih eksplisit dengan `--value-column`.

## Dataset dan analisis eksperimen

Pemilihan eksperimen merupakan langkah manual. Salin atau siapkan dataset yang
memang telah dipilih ke folder yang sesuai di `analysis/data/`; tools tidak
memindahkan atau mengategorikan hasil akuisisi. Untuk kompatibilitas dengan
`analysis/analyze_experiment.py`, file eksperimen harus memakai format
`timestamp_ms,weight_g` dan nilai berat dalam gram yang sudah dikalibrasi.
CSV RAW tidak boleh dianggap sebagai gram tanpa kalibrasi yang ditentukan
pengguna.

Script analisis eksperimen, algoritma statistik, dan lokasi output
`analysis/results/` tidak diubah oleh tools ini.
