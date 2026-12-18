# Audit teknis: rumus filtering load cell

Audit ini memeriksa source code aktual di `firmware/` dan `analysis/`. Status mengacu pada perhitungan yang dijalankan, bukan nama file atau komentar semata.

| Rumus | Ditemukan di kode? | Status | File/Fungsi | Fungsi sebenarnya |
| ----- | ------------------ | ------ | ----------- | ----------------- |
| Moving Average, `y[n] = (1/N) Σ x[n-k]`, `k=0...N-1` | Ya | **IMPLEMENTED IN CODE** | `firmware/esp8266_hx711_oled/esp8266_hx711_oled.ino`, `hitungMovingAverage(float dataBaru)` (197–224), dipanggil pada 1565–1568 | Memelihara circular buffer dan running sum; mengurangi nilai terlama saat penuh, menambahkan data baru, lalu mengembalikan `movingSum / movingCount`. Setelah buffer penuh (`movingCount == MOVING_AVERAGE_N`), ini sama dengan trailing MA N titik. Sebelum penuh, program memakai rata-rata parsial `movingCount`, bukan pembagi N. |
| Moving Average pada dataset analisis | Ya | **USED FOR ANALYSIS** | `analysis/moving_average.py`, `calculate_moving_average(values, window)` (104–106); diterapkan pada 657–659 | `values.rolling(window=window, min_periods=window).mean()` menghitung trailing MA untuk dataset; output belum tersedia sampai window penuh. Ini script analisis, bukan firmware ESP8266. |
| EMA, `y[n] = αx[n] + (1-α)y[n-1]` | Tidak | **NOT FOUND** | Tidak ditemukan di source `firmware/` atau `analysis/` | Tidak ada update rekursif EMA yang ditemukan. Kemunculan `alpha` di analysis/plot hanya mengatur transparansi visual Matplotlib (`alpha=0.3`, `0.75`), bukan koefisien filter. |
| `α = 2/(N+1)` | Tidak | **NOT FOUND** | Tidak ditemukan di source `firmware/` atau `analysis/` | Tidak ada perhitungan koefisien EMA tersebut. |
| Frekuensi null, `f_null = Fs/N` | Tidak | **NOT FOUND** | Tidak ditemukan di source `firmware/` atau `analysis/` | Tidak ada perhitungan frekuensi null atau pasangan `Fs/N` untuk respons filter. |
| Gain MA, `H(f) = |sin(πfN/Fs) / (N sin(πf/Fs))|` | Tidak | **NOT FOUND** | Tidak ditemukan di source `firmware/` atau `analysis/` | Tidak ada evaluasi fungsi sinus untuk respons frekuensi/gain MA. Script analisis menghasilkan statistik dan plot data hasil filtering, bukan kurva teoritis H(f). |

## Bukti source code

- Firmware menyimpan sampel dan state di `movingBuffer`, `movingIndex`, `movingCount`, dan `movingSum` (baris 149–162). `hitungMovingAverage` mengurangi sampel lama ketika window penuh (201–203), menambah sampel baru ke buffer dan running sum (205–209), memperbarui indeks/jumlah sampel (211–221), lalu membagi jumlah dengan `movingCount` (223–224).
- Jalur pengukuran normal mengambil `massaRaw` dan menyerahkannya ke `hitungMovingAverage`, hasilnya menjadi `massaGram` (baris 1547–1568). Jadi filtering firmware dilakukan pada nilai massa hasil konversi raw, satu sampel per interval pengukuran.
- `analysis/moving_average.py` memanggil fungsi pandas tersebut untuk tiap window dataset (baris 657–659). Ini pemrosesan offline, terpisah dari algoritma firmware.
- Pencarian source `firmware/` dan `analysis/` untuk EMA, koefisien `α`, `Fs/N`, dan fungsi sinus/respons frekuensi tidak menemukan implementasi yang menjalankan rumus-rumus tersebut. Komentar/dokumentasi tidak dipakai sebagai bukti implementasi.

## Kesimpulan

Rumus filtering yang benar-benar berjalan pada ESP8266 adalah trailing Moving Average dengan circular buffer dan running sum. Secara matematis, rumus MA N titik berlaku setelah buffer terisi penuh; pada masa awal program menggunakan rata-rata parsial.

Script Python juga menerapkan Moving Average untuk analisis dataset, dengan output hanya ketika window penuh. Tidak ditemukan bahwa EMA, rumus `α = 2/(N+1)`, frekuensi null, atau gain/respons frekuensi MA dihitung oleh program. Berdasarkan source yang diperiksa, tidak ada dasar teknis untuk menyatakan semua rumus tersebut dimasukkan atau dijalankan di program. Klaim bahwa rumus-rumus terakhir diimplementasikan tidak didukung source code; bila muncul pada slide, rumus itu hanya dapat disebut analisis teoritis jika ada bukti perhitungan terpisah di luar source repository ini.
