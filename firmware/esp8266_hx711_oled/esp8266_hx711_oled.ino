#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "HX711.h"

// =====================================================
// PIN ESP8266
// =====================================================
#define OLED_SDA D2
#define OLED_SCL D1

#define HX711_DOUT D6
#define HX711_SCK  D5

// =====================================================
// OLED
// =====================================================
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
#define OLED_ADDRESS 0x3C

Adafruit_SSD1306 display(
  SCREEN_WIDTH,
  SCREEN_HEIGHT,
  &Wire,
  OLED_RESET
);

bool oledSiap = false;

// =====================================================
// HX711 & PARAMETER
// =====================================================
HX711 timbangan;

// Massa yang BENAR-BENAR digantung saat kalibrasi
const float MASSA_ACUAN_G = 1000.0f;

// Jumlah sampel sesuai prosedur
const byte SAMPEL_KALIBRASI = 20;
const byte SAMPEL_UKUR = 5;

// =====================================================
// TIMEOUT
// =====================================================
const unsigned long TIMEOUT_AWAL_MS      = 3000UL;
const unsigned long TIMEOUT_DATA_MS      = 1000UL;
const unsigned long WAKTU_STABILISASI_MS = 2000UL;
const unsigned long WAKTU_COBA_ULANG_MS  = 1000UL;

// =====================================================
// INTERVAL PENGUKURAN
// =====================================================
const unsigned long INTERVAL_UKUR_MS = 500UL;

// =====================================================
// BATAS KESTABILAN
// =====================================================
const float BATAS_SPREAD_COUNTS = 1500.0f;

// =====================================================
// STATE
// =====================================================
enum Status {
  ST_STABILISASI,
  ST_TARE,
  ST_TUNGGU_ACUAN,
  ST_KALIBRASI,
  ST_KAL_OK,
  ST_UKUR,
  ST_ERROR
};

Status status = ST_STABILISASI;

// =====================================================
// TIMER
// =====================================================
unsigned long waktuStatus = 0;
unsigned long waktuUkurTerakhir = 0;

// =====================================================
// VARIABEL KALIBRASI
// =====================================================

// C0 = titik nol / zero point
float titikNol = 0.0f;

// K = faktor kalibrasi dalam counts/gram
float faktorKalibrasi = 0.0f;

bool sudahTare = false;
bool sudahKalibrasi = false;

// =====================================================
// OLED HELPER
// =====================================================

void tampil(
  const char* baris1,
  const char* baris2
) {

  if (!oledSiap) {
    return;
  }

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(2);

  display.setCursor(0, 8);
  display.print(baris1);

  display.setCursor(0, 36);
  display.print(baris2);

  display.display();
}

// =====================================================
// OLED TARE
// =====================================================

void tampilTare() {

  if (!oledSiap) {
    return;
  }

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);

  display.setCursor(0, 0);
  display.print(F("KALIBRASI HX711"));

  display.setTextSize(2);

  display.setCursor(0, 18);
  display.print(F("Kirim Z"));

  display.setTextSize(1);

  display.setCursor(0, 48);
  display.print(F("Kait kosong & stabil"));

  display.display();
}

// =====================================================
// OLED MENUNGGU MASSA ACUAN
// =====================================================

void tampilTungguAcuan() {

  if (!oledSiap) {
    return;
  }

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);

  display.setCursor(0, 0);
  display.print(F("ZERO OK"));

  display.setTextSize(2);

  display.setCursor(0, 16);
  display.print(F("Pasang"));

  display.setCursor(0, 38);
  display.print(F("1000 g"));

  display.display();
}

// =====================================================
// OLED KALIBRASI
// =====================================================

void tampilKalibrasi() {

  if (!oledSiap) {
    return;
  }

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);

  display.setCursor(0, 0);
  display.print(F("MASSA ACUAN"));

  display.setTextSize(2);

  display.setCursor(0, 18);
  display.print(F("1000 g"));

  display.setTextSize(1);

  display.setCursor(0, 48);
  display.print(F("Menghitung K..."));

  display.display();
}

// =====================================================
// OLED KALIBRASI BERHASIL
// =====================================================

void tampilKalibrasiOK() {

  if (!oledSiap) {
    return;
  }

  char teksK[20];

  dtostrf(
    faktorKalibrasi,
    1,
    2,
    teksK
  );

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);

  display.setCursor(0, 0);
  display.print(F("KALIBRASI OK"));

  display.setCursor(0, 18);
  display.print(F("K = "));
  display.print(teksK);

  display.setCursor(0, 40);
  display.print(F("Lepas acuan"));

  display.display();
}

// =====================================================
// OLED HASIL MASSA
// =====================================================

void tampilMassa(
  float massaGram
) {

  if (!oledSiap) {
    return;
  }

  char teksMassa[20];

  dtostrf(
    massaGram,
    1,
    1,
    teksMassa
  );

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);

  display.setCursor(0, 0);
  display.print(F("MASSA"));

  display.setTextSize(2);

  display.setCursor(0, 20);
  display.print(teksMassa);

  display.setTextSize(1);

  display.setCursor(100, 27);
  display.print(F("g"));

  display.display();
}

// =====================================================
// OLED ERROR
// =====================================================

void tampilError() {

  if (!oledSiap) {
    return;
  }

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(2);

  display.setCursor(0, 8);
  display.print(F("HX711"));

  display.setCursor(0, 36);
  display.print(F("ERROR"));

  display.display();
}

// =====================================================
// BACA RATA-RATA RAW + SEBARAN
// =====================================================

bool bacaRataRata(
  byte jumlahSampel,
  float &hasil,
  float &sebaran
) {

  double total = 0.0;

  long nilaiMin = 0;
  long nilaiMaks = 0;

  for (
    byte i = 0;
    i < jumlahSampel;
    i++
  ) {

    // Tunggu HX711 siap sebelum setiap pembacaan
    if (
      !timbangan.wait_ready_timeout(
        TIMEOUT_DATA_MS
      )
    ) {

      return false;
    }

    long nilai = timbangan.read();

    if (
      i == 0 ||
      nilai < nilaiMin
    ) {

      nilaiMin = nilai;
    }

    if (
      i == 0 ||
      nilai > nilaiMaks
    ) {

      nilaiMaks = nilai;
    }

    total += nilai;
  }

  // Rata-rata
  hasil =
    total /
    jumlahSampel;

  // Spread = maksimum - minimum
  sebaran =
    (float)(
      nilaiMaks - nilaiMin
    );

  return true;
}

// =====================================================
// PINDAH STATE
// =====================================================

void pindah(
  Status baru
) {

  status = baru;

  waktuStatus = millis();

  switch (baru) {

    // -------------------------------------------------
    // STABILISASI
    // -------------------------------------------------

    case ST_STABILISASI:

      tampil(
        "HX711",
        "Loading..."
      );

      break;

    // -------------------------------------------------
    // TARE
    // -------------------------------------------------

    case ST_TARE:

      tampilTare();

      Serial.println();
      Serial.println(
        F("================================")
      );

      Serial.println(
        F("TAHAP 1 - ZERO / TARE")
      );

      Serial.println(
        F("Pastikan kait kosong dan stabil.")
      );

      Serial.println(
        F("Kirim 'z' untuk mengambil C0.")
      );

      Serial.println(
        F("================================")
      );

      break;

    // -------------------------------------------------
    // MASSA ACUAN
    // -------------------------------------------------

    case ST_TUNGGU_ACUAN:

      tampilTungguAcuan();

      Serial.println();
      Serial.println(
        F("================================")
      );

      Serial.println(
        F("TAHAP 2 - MASSA ACUAN")
      );

      Serial.print(
        F("Pasang massa acuan = ")
      );

      Serial.print(
        MASSA_ACUAN_G,
        1
      );

      Serial.println(
        F(" g")
      );

      Serial.println(
        F("Tunggu stabil.")
      );

      Serial.println(
        F("Kirim 'c' untuk kalibrasi.")
      );

      Serial.println(
        F("================================")
      );

      break;

    // -------------------------------------------------
    // KALIBRASI
    // -------------------------------------------------

    case ST_KALIBRASI:

      tampilKalibrasi();

      Serial.println();

      Serial.println(
        F("Mengambil C1...")
      );

      break;

    // -------------------------------------------------
    // KALIBRASI BERHASIL
    // -------------------------------------------------

    case ST_KAL_OK:

      tampilKalibrasiOK();

      Serial.println();
      Serial.println(
        F("================================")
      );

      Serial.println(
        F("KALIBRASI BERHASIL")
      );

      Serial.print(
        F("K = ")
      );

      Serial.print(
        faktorKalibrasi,
        4
      );

      Serial.println(
        F(" counts/g")
      );

      Serial.println(
        F("Lepaskan massa acuan.")
      );

      Serial.println(
        F("Masuk mode pengukuran...")
      );

      Serial.println(
        F("================================")
      );

      break;

    // -------------------------------------------------
    // PENGUKURAN
    // -------------------------------------------------

    case ST_UKUR:

      Serial.println();
      Serial.println(
        F("================================")
      );

      Serial.println(
        F("MODE PENGUKURAN")
      );

      Serial.println(
        F("RAW -> MASSA")
      );

      Serial.println(
        F("================================")
      );

      break;

    // -------------------------------------------------
    // ERROR
    // -------------------------------------------------

    case ST_ERROR:

      tampilError();

      break;
  }
}

// =====================================================
// ERROR
// =====================================================

void masukError() {

  Serial.println();

  Serial.println(
    F("ERROR: HX711 tidak merespons.")
  );

  Serial.println(
    F("Periksa DOUT, SCK, VCC, dan GND.")
  );

  pindah(
    ST_ERROR
  );
}

// =====================================================
// SETUP
// =====================================================

void setup() {

  Serial.begin(115200);

  delay(300);

  Serial.println();

  Serial.println(
    F("================================")
  );

  Serial.println(
    F("HX711 LOAD CELL - ESP8266")
  );

  Serial.println(
    F("Kalibrasi sesuai prosedur")
  );

  Serial.println(
    F("================================")
  );

  // ===================================================
  // OLED
  // ===================================================

  Wire.begin(
    OLED_SDA,
    OLED_SCL
  );

  Wire.setClock(400000);

  oledSiap =
    display.begin(
      SSD1306_SWITCHCAPVCC,
      OLED_ADDRESS
    );

  if (!oledSiap) {

    Serial.println(
      F("OLED gagal diinisialisasi.")
    );

  } else {

    Serial.println(
      F("OLED siap.")
    );
  }

  // ===================================================
  // HX711
  // ===================================================

  timbangan.begin(
    HX711_DOUT,
    HX711_SCK
  );

  // ===================================================
  // MULAI PROSES
  // ===================================================

  pindah(
    ST_STABILISASI
  );
}

// =====================================================
// LOOP
// =====================================================

void loop() {

  float rata = 0.0f;
  float sebaran = 0.0f;

  switch (status) {

    // =================================================
    // STABILISASI HX711
    // =================================================

    case ST_STABILISASI:

      if (
        !timbangan.wait_ready_timeout(
          TIMEOUT_AWAL_MS
        )
      ) {

        masukError();

        break;
      }

      if (
        millis() - waktuStatus >=
        WAKTU_STABILISASI_MS
      ) {

        pindah(
          ST_TARE
        );
      }

      break;

    // =================================================
    // TARE / ZERO
    // =================================================

    case ST_TARE:

      if (
        Serial.available() > 0
      ) {

        char perintah =
          Serial.read();

        if (
          perintah == 'z' ||
          perintah == 'Z'
        ) {

          Serial.println();

          Serial.println(
            F("Mengambil pembacaan titik nol...")
          );

          // -------------------------------------------
          // Ambil C0
          // -------------------------------------------

          if (
            !bacaRataRata(
              SAMPEL_KALIBRASI,
              rata,
              sebaran
            )
          ) {

            masukError();

            break;
          }

          // -------------------------------------------
          // Cek kestabilan
          // -------------------------------------------

          if (
            sebaran >
            BATAS_SPREAD_COUNTS
          ) {

            Serial.print(
              F("Tare tidak stabil. Spread = ")
            );

            Serial.print(
              sebaran,
              0
            );

            Serial.println(
              F(" counts.")
            );

            Serial.println(
              F("Jaga kait tetap kosong dan stabil, lalu kirim z lagi.")
            );

            tampil(
              "TARE",
              "ULANGI Z"
            );

            break;
          }

          // -------------------------------------------
          // Simpan C0
          // -------------------------------------------

          titikNol =
            rata;

          sudahTare =
            true;

          Serial.println();

          Serial.println(
            F("TARE BERHASIL")
          );

          Serial.print(
            F("C0 = ")
          );

          Serial.print(
            titikNol,
            1
          );

          Serial.println(
            F(" counts")
          );

          // Lanjut menunggu massa acuan
          pindah(
            ST_TUNGGU_ACUAN
          );
        }
      }

      break;

    // =================================================
    // MENUNGGU MASSA ACUAN
    // =================================================

    case ST_TUNGGU_ACUAN:

      if (
        Serial.available() > 0
      ) {

        char perintah =
          Serial.read();

        if (
          perintah == 'c' ||
          perintah == 'C'
        ) {

          if (
            !sudahTare
          ) {

            Serial.println(
              F("ERROR: lakukan tare terlebih dahulu.")
            );

            pindah(
              ST_TARE
            );

            break;
          }

          Serial.println();

          Serial.println(
            F("Massa acuan dipasang secara manual.")
          );

          Serial.print(
            F("Pastikan massa acuan = ")
          );

          Serial.print(
            MASSA_ACUAN_G,
            1
          );

          Serial.println(
            F(" g.")
          );

          // Mulai pengambilan C1
          pindah(
            ST_KALIBRASI
          );
        }
      }

      break;

    // =================================================
    // KALIBRASI
    // =================================================

    case ST_KALIBRASI: {

      // -----------------------------------------------
      // Ambil C1
      // -----------------------------------------------

      if (
        !bacaRataRata(
          SAMPEL_KALIBRASI,
          rata,
          sebaran
        )
      ) {

        masukError();

        break;
      }

      // Scope case ini sengaja menggunakan { }
      // agar variabel lokal aman dari case berikutnya.

      float c1 =
        rata;

      float perubahanCounts =
        c1 - titikNol;

      // -----------------------------------------------
      // Tampilkan C1
      // -----------------------------------------------

      Serial.print(
        F("C1 = ")
      );

      Serial.print(
        c1,
        1
      );

      Serial.println(
        F(" counts")
      );

      Serial.print(
        F("C1 - C0 = ")
      );

      Serial.print(
        perubahanCounts,
        1
      );

      Serial.println(
        F(" counts")
      );

      Serial.print(
        F("Spread C1 = ")
      );

      Serial.print(
        sebaran,
        0
      );

      Serial.println(
        F(" counts")
      );

      // -----------------------------------------------
      // Validasi kestabilan
      // -----------------------------------------------

      if (
        sebaran >
        BATAS_SPREAD_COUNTS
      ) {

        Serial.println(
          F("C1 tidak stabil.")
        );

        Serial.println(
          F("Tunggu beban stabil lalu kirim c lagi.")
        );

        pindah(
          ST_TUNGGU_ACUAN
        );

        break;
      }

      // -----------------------------------------------
      // Validasi perubahan
      // -----------------------------------------------

      if (
        perubahanCounts == 0.0f
      ) {

        Serial.println(
          F("C1 sama dengan C0.")
        );

        Serial.println(
          F("Tidak ada perubahan pembacaan.")
        );

        Serial.println(
          F("Periksa massa acuan dan dudukan load cell.")
        );

        pindah(
          ST_TUNGGU_ACUAN
        );

        break;
      }

      // -----------------------------------------------
      // HITUNG FAKTOR KALIBRASI
      //
      // K = (C1 - C0) / MASSA_ACUAN_G
      //
      // Tanda K dipertahankan.
      // -----------------------------------------------

      faktorKalibrasi =
        perubahanCounts /
        MASSA_ACUAN_G;

      sudahKalibrasi =
        true;

      Serial.println();

      Serial.print(
        F("Faktor K = ")
      );

      Serial.print(
        faktorKalibrasi,
        4
      );

      Serial.println(
        F(" counts/g")
      );

      // Kalibrasi selesai
      pindah(
        ST_KAL_OK
      );

      break;
    }

    // =================================================
    // KALIBRASI BERHASIL
    // =================================================

    case ST_KAL_OK:

      if (
        millis() - waktuStatus >=
        WAKTU_STABILISASI_MS
      ) {

        Serial.println();

        Serial.println(
          F("Kalibrasi selesai.")
        );

        Serial.println(
          F("Sistem siap mengukur massa.")
        );

        Serial.println(
          F("[CALIBRATION_DONE]")
        );

        pindah(
          ST_UKUR
        );
      }

      break;

    // =================================================
    // MODE PENGUKURAN
    // =================================================

    case ST_UKUR: {

      // Scope { } sengaja dipakai karena
      // ada deklarasi float massaGram di bawah.

      if (
        !sudahTare ||
        !sudahKalibrasi
      ) {

        Serial.println(
          F("Kalibrasi belum lengkap.")
        );

        pindah(
          ST_TARE
        );

        break;
      }

      // -----------------------------------------------
      // Interval pengukuran 500 ms
      // -----------------------------------------------

      if (
        millis() - waktuUkurTerakhir <
        INTERVAL_UKUR_MS
      ) {

        break;
      }

      waktuUkurTerakhir =
        millis();

      // -----------------------------------------------
      // Ambil rata-rata pembacaan
      // -----------------------------------------------

      if (
        !bacaRataRata(
          SAMPEL_UKUR,
          rata,
          sebaran
        )
      ) {

        masukError();

        break;
      }

      // -----------------------------------------------
      // HITUNG MASSA
      //
      // m = (C - C0) / K
      // -----------------------------------------------

      float massaGram =
        (
          rata - titikNol
        ) /
        faktorKalibrasi;

      // -----------------------------------------------
      // SERIAL MONITOR
      // -----------------------------------------------

      Serial.print(
        F("ADC = ")
      );

      Serial.print(
        rata,
        1
      );

      Serial.print(
        F(" counts | Massa = ")
      );

      Serial.print(
        massaGram,
        1
      );

      Serial.println(
        F(" g")
      );

      // -----------------------------------------------
      // OLED
      // -----------------------------------------------

      tampilMassa(
        massaGram
      );

      break;
    }

    // =================================================
    // ERROR
    // =================================================

    case ST_ERROR:

      if (
        millis() - waktuStatus >=
        WAKTU_COBA_ULANG_MS
      ) {

        waktuStatus =
          millis();

        if (
          timbangan.is_ready()
        ) {

          Serial.println();

          Serial.println(
            F("HX711 kembali merespons.")
          );

          Serial.println(
            F("Mengulang proses kalibrasi.")
          );

          // -------------------------------------------
          // Reset status kalibrasi
          // -------------------------------------------

          sudahTare =
            false;

          sudahKalibrasi =
            false;

          titikNol =
            0.0f;

          faktorKalibrasi =
            0.0f;

          // Mulai ulang
          pindah(
            ST_STABILISASI
          );
        }
      }

      break;
  }
}