# Prosedur Kalibrasi dan Pengukuran

## Referensi Prosedur

Prosedur kalibrasi pada project ini mengacu pada prosedur yang digunakan dalam materi eksperimen HX711 dan load cell.

Prosedur tersebut digunakan sebagai dasar untuk menentukan hubungan antara pembacaan mentah (RAW/counts) dari HX711 dengan massa yang diberikan pada load cell.

Dokumen referensi menjelaskan proses:

1. menentukan titik nol (zero point / tare);
2. membaca load cell dengan massa referensi;
3. menentukan perubahan pembacaan RAW;
4. menghitung faktor kalibrasi;
5. menggunakan faktor tersebut untuk mengubah pembacaan RAW menjadi massa.

## 1. Zero Point / Tare

Sebelum kalibrasi dilakukan, load cell harus berada dalam kondisi tanpa beban eksperimen.

Sistem mengambil sejumlah pembacaan RAW dan menghitung nilai rata-ratanya sebagai titik nol:

`C0 = rata-rata pembacaan RAW tanpa beban`

Nilai `C0` menjadi referensi untuk pembacaan berikutnya.

Penting untuk dicatat bahwa nilai RAW dari HX711 tidak harus bernilai nol ketika load cell tidak diberi beban. Nilai tersebut merupakan keluaran ADC mentah dan dapat memiliki offset. Karena itu, yang digunakan sebagai titik nol adalah hasil proses tare, bukan asumsi bahwa RAW harus bernilai `0`.

## 2. Massa Referensi

Setelah titik nol diperoleh, massa referensi dengan nilai yang telah diketahui ditempatkan pada load cell.

Pada prosedur referensi project ini digunakan massa acuan:

`M_ref = 1000 g`

Sistem kemudian mengambil pembacaan RAW setelah massa referensi berada dalam kondisi stabil.

Nilai tersebut dinyatakan sebagai:

`C1 = rata-rata pembacaan RAW dengan massa referensi`

## 3. Perubahan Pembacaan RAW

Perubahan pembacaan akibat massa referensi dihitung dengan:

`ΔC = C1 - C0`

Tanda positif atau negatif dari perubahan ini harus dipertahankan karena arah perubahan RAW bergantung pada konfigurasi load cell dan HX711.

Nilai absolut dapat digunakan untuk memeriksa besar perubahan sinyal, tetapi tanda perubahan tetap digunakan dalam perhitungan faktor kalibrasi.

## 4. Faktor Kalibrasi

Faktor kalibrasi dihitung berdasarkan hubungan antara perubahan RAW dan massa referensi:

`K = (C1 - C0) / M_ref`

Dengan massa referensi 1000 gram:

`K = (C1 - C0) / 1000`

Satuan faktor kalibrasi adalah counts/gram.

Faktor ini digunakan untuk mengubah pembacaan RAW menjadi estimasi massa.

## 5. Pengukuran Massa

Setelah faktor kalibrasi diperoleh, pembacaan massa dihitung menggunakan:

`M = (C - C0) / K`

dengan:

- `C` = pembacaan RAW saat pengukuran;
- `C0` = titik nol hasil tare;
- `K` = faktor kalibrasi;
- `M` = massa hasil pengukuran dalam gram.

Dengan pendekatan tersebut, massa referensi digunakan untuk menentukan faktor konversi dan bukan sebagai batas bahwa sistem hanya dapat mengukur massa sebesar 1000 gram.

## 6. Jumlah Sampel

Implementasi project menggunakan averaging untuk mengurangi pengaruh fluktuasi pembacaan.

Konfigurasi prosedur eksperimen yang menjadi acuan:

- Sampel kalibrasi: 20 pembacaan
- Sampel pengukuran: 5 pembacaan
- Interval pengukuran: 500 ms

Parameter tersebut mengikuti prosedur pada materi referensi dan dapat digunakan sebagai dasar konfigurasi eksperimen.

## 7. Tahap Validasi RAW

Sebelum melakukan kalibrasi, project memiliki tahap validasi pembacaan RAW.

Pada tahap ini sistem belum menghitung massa dan belum menggunakan massa referensi.

Tujuannya adalah memastikan terlebih dahulu bahwa:

- ESP8266 dapat berkomunikasi dengan HX711;
- HX711 menghasilkan pembacaan RAW;
- pembacaan RAW berubah ketika load cell menerima gaya/beban;
- pembacaan dapat direkam melalui Serial;
- Python dapat menerima dan menyimpan data.

Contoh pembacaan:

`RAW = -7073.8`

`RAW = -6922.6`

`RAW = -4509.0`

Nilai RAW tidak harus bernilai positif atau mendekati nol. Yang menjadi perhatian pada tahap validasi adalah respons dan konsistensi perubahan pembacaan terhadap kondisi mekanis load cell.

## 8. Hubungan dengan Python Data Pipeline

Firmware ESP8266 bertanggung jawab terhadap akuisisi data dari HX711 dan pengiriman data melalui Serial.

Python digunakan untuk menerima dan mengolah data tersebut.

Pipeline project dipisahkan menjadi:

ESP8266 + HX711  
↓  
Serial RAW acquisition  
↓  
`tools/record_serial.py`  
↓  
Raw acquisition dataset  
↓  
Basic processing / averaging  
↓  
Pemilihan dataset berdasarkan kondisi eksperimen  
↓  
`analysis/data/1kg`, `2kg`, `3kg`, `4kg`, `5kg`  
↓  
`analysis/analyze_experiment.py`  
↓  
`results/`

Python acquisition tools tidak menentukan bahwa suatu pembacaan merupakan 1 kg, 2 kg, 3 kg, 4 kg, atau 5 kg berdasarkan nilai RAW.

Label massa diberikan berdasarkan kondisi eksperimen yang sebenarnya dilakukan.

## 9. Dataset Eksperimen

Setelah sistem terkalibrasi dan pembacaan telah divalidasi, dilakukan pengujian menggunakan beberapa massa yang telah ditentukan.

Dataset dapat dikelompokkan berdasarkan massa eksperimen:

```text
analysis/data/
├── 1kg/
├── 2kg/
├── 3kg/
├── 4kg/
└── 5kg/
```

Setiap folder merepresentasikan kondisi eksperimen yang diketahui.

Sebagai contoh, ketika dilakukan pengujian menggunakan massa 1 kg, data dari pengujian tersebut dapat disimpan pada:

`analysis/data/1kg/`

Demikian pula untuk massa lainnya.

Pengelompokan tersebut merupakan metadata eksperimen, bukan hasil klasifikasi otomatis berdasarkan nilai RAW.

## 10. Advanced Analysis

Setelah dataset eksperimen dipilih dan dikelompokkan, analisis tingkat lanjut dilakukan menggunakan:

`analysis/analyze_experiment.py`

Tahap ini dapat digunakan untuk mengevaluasi karakteristik pembacaan berdasarkan data eksperimen yang telah ditentukan.

Analisis dapat mencakup statistik, distribusi pembacaan, perbandingan antar massa, error pengukuran, repeatability, precision, serta visualisasi sesuai implementasi script.

Dengan demikian, proses akuisisi data tidak dicampurkan dengan proses interpretasi hasil eksperimen.

## 11. Status Implementasi

Project dikembangkan secara bertahap.

### Tahap 1 — Validasi RAW

Status: sedang digunakan.

Fokus:

- komunikasi ESP8266–HX711;
- pembacaan RAW;
- tare;
- tampilan RAW pada OLED;
- pengiriman RAW melalui Serial;
- recording melalui Python.

Pada tahap ini belum dilakukan konversi RAW menjadi gram.

### Tahap 2 — Kalibrasi

Tahap berikutnya mengikuti prosedur:

`C0 → massa referensi → C1 → K`

Massa referensi digunakan untuk memperoleh faktor kalibrasi.

### Tahap 3 — Pengukuran

Setelah faktor kalibrasi diperoleh, sistem dapat menghasilkan estimasi massa berdasarkan:

`M = (C - C0) / K`

### Tahap 4 — Eksperimen

Pengujian dilakukan menggunakan massa yang telah ditentukan dan hasilnya dikelompokkan sebagai dataset eksperimen.

### Tahap 5 — Analisis

Dataset yang telah dipilih dianalisis menggunakan pipeline Python untuk memperoleh karakteristik performa sistem.