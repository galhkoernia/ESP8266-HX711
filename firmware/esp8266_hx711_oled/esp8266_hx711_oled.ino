#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "HX711.h"

// =====================================================
// PIN ESP8266 (tidak diubah)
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

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);
bool oledSiap = false;

// =====================================================
// HX711 & PARAMETER
// =====================================================
HX711 timbangan;

const float MASSA_ACUAN_G = 1000.0f;
const byte SAMPEL_KALIBRASI = 20;
const byte SAMPEL_UKUR = 5;

const unsigned long TIMEOUT_AWAL_MS       = 3000UL;
const unsigned long TIMEOUT_DATA_MS       = 1000UL;
const unsigned long WAKTU_STABILISASI_MS  = 2000UL;
const unsigned long WAKTU_TAMPIL_CAL_MS   = 2000UL;
const unsigned long WAKTU_COBA_ULANG_MS   = 1000UL;

// Parameter kalibrasi tetap disimpan untuk tahap berikutnya.
// Belum digunakan pada mode RAW.
const float AMBANG_PERUBAHAN_COUNTS = 10000.0f;
const float BATAS_STABIL_COUNTS     = 1000.0f;
const float BATAS_SPREAD_COUNTS     = 1500.0f;
const byte  STABIL_BERTURUT         = 3;

// =====================================================
// VARIABEL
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
unsigned long waktuStatus = 0;

float titikNol = 0.0f;          // C0
float faktorKalibrasi = 0.0f;   // K

byte hitungStabil = 0;
float rataSebelumnya = 0.0f;

// =====================================================
// OLED HELPER
// =====================================================

// Layar umum
void tampil(const char* baris1, const char* baris2) {
  if (!oledSiap) return;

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
// OLED RAW
// =====================================================
void tampilRAW(float raw) {
  if (!oledSiap) return;

  char teksRaw[20];
  dtostrf(raw, 1, 1, teksRaw);

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);
  display.setCursor(0, 0);
  display.print(F("HX711 READY"));

  display.setCursor(0, 18);
  display.print(F("RAW"));

  display.setTextSize(2);
  display.setCursor(0, 34);
  display.print(teksRaw);

  display.display();
}

// =====================================================
// BACA RATA-RATA RAW ADC + SEBARAN
// =====================================================
bool bacaRataRata(byte jumlahSampel, float &hasil, float &sebaran) {
  double total = 0.0;
  long nilaiMin = 0;
  long nilaiMaks = 0;

  for (byte i = 0; i < jumlahSampel; i++) {

    if (!timbangan.wait_ready_timeout(TIMEOUT_DATA_MS)) {
      return false;
    }

    long nilai = timbangan.read();

    if (i == 0 || nilai < nilaiMin) {
      nilaiMin = nilai;
    }

    if (i == 0 || nilai > nilaiMaks) {
      nilaiMaks = nilai;
    }

    total += nilai;
  }

  hasil = total / jumlahSampel;
  sebaran = (float)(nilaiMaks - nilaiMin);

  return true;
}

// =====================================================
// PINDAH STATE
// =====================================================
void pindah(Status baru) {
  status = baru;
  waktuStatus = millis();

  switch (baru) {

    case ST_STABILISASI:
      tampil("HX711", "Loading...");
      break;

    case ST_TARE:
      tampil("HX711", "Zeroing...");
      break;

    case ST_TUNGGU_ACUAN:
      // State ini tidak lagi digunakan untuk menunggu
      // massa acuan pada mode sekarang.
      break;

    case ST_KALIBRASI:
      tampil("KALIBRASI", "1000 g");
      break;

    case ST_KAL_OK:
      tampil("CAL OK", "Lepas 1kg");
      break;

    case ST_UKUR:
      tampil("HX711", "READY");
      Serial.println(F("Mode pembacaan RAW."));
      break;

    case ST_ERROR:
      tampil("HX711", "ERROR");
      break;
  }
}

// =====================================================
// ERROR
// =====================================================
void masukError() {
  Serial.println(
    F("ERROR: HX711 tidak merespons. Periksa DOUT, SCK, VCC, GND.")
  );

  pindah(ST_ERROR);
}

// =====================================================
// SETUP
// =====================================================
void setup() {

  Serial.begin(115200);
  delay(300);

  Serial.println();
  Serial.println(F("HX711 LOAD CELL - ESP8266"));

  // OLED
  Wire.begin(OLED_SDA, OLED_SCL);
  Wire.setClock(400000);

  oledSiap = display.begin(
    SSD1306_SWITCHCAPVCC,
    OLED_ADDRESS
  );

  if (!oledSiap) {
    Serial.println(F("OLED gagal diinisialisasi (lanjut tanpa OLED)."));
  }

  // HX711
  timbangan.begin(HX711_DOUT, HX711_SCK);

  pindah(ST_STABILISASI);
}

// =====================================================
// LOOP
// =====================================================
void loop() {

  float rata = 0.0f;
  float sebaran = 0.0f;

  switch (status) {

    // -------------------------------------------------
    // STABILISASI HX711
    // -------------------------------------------------
    case ST_STABILISASI:

      if (!timbangan.wait_ready_timeout(TIMEOUT_AWAL_MS)) {
        masukError();
        break;
      }

      if (millis() - waktuStatus >= WAKTU_STABILISASI_MS) {
        pindah(ST_TARE);
      }

      break;

    // -------------------------------------------------
    // TARE / ZEROING
    // -------------------------------------------------
    case ST_TARE:

      if (!bacaRataRata(
            SAMPEL_KALIBRASI,
            rata,
            sebaran
          )) {

        masukError();
        break;
      }

      if (sebaran > BATAS_SPREAD_COUNTS) {

        Serial.print(F("Tare tidak stabil (sebaran = "));
        Serial.print(sebaran, 0);
        Serial.println(F("), ulangi..."));

        break;
      }

      titikNol = rata;

      Serial.print(F("C0 = "));
      Serial.print(titikNol, 1);
      Serial.println(F(" counts"));

      // =================================================
      // PERUBAHAN UTAMA:
      // Tidak menunggu acuan 1000 g.
      // Langsung masuk mode pembacaan RAW.
      // =================================================
      pindah(ST_UKUR);

      break;

    // -------------------------------------------------
    // MODE RAW
    // -------------------------------------------------
    case ST_UKUR:

      if (!bacaRataRata(
            SAMPEL_UKUR,
            rata,
            sebaran
          )) {

        masukError();
        break;
      }

      // Hanya tampilkan RAW.
      // Tidak ada DELTA.
      // Tidak ada perhitungan massa gram.
      Serial.print(F("RAW = "));
      Serial.println(rata, 1);

      tampilRAW(rata);

      break;

    // -------------------------------------------------
    // STATE KALIBRASI
    // -------------------------------------------------
    // Tetap dipertahankan untuk tahap kalibrasi berikutnya,
    // tetapi belum dipanggil pada mode sekarang.
    case ST_KALIBRASI: {

      if (!bacaRataRata(
            SAMPEL_KALIBRASI,
            rata,
            sebaran
          )) {

        masukError();
        break;
      }

      float c1 = rata;
      float perubahanCounts = c1 - titikNol;

      Serial.print(F("C1 = "));
      Serial.print(c1, 1);
      Serial.println(F(" counts"));

      Serial.print(F("C1 - C0 = "));
      Serial.print(perubahanCounts, 1);
      Serial.println(F(" counts"));

      if (
        sebaran > BATAS_SPREAD_COUNTS ||
        fabs(perubahanCounts) < AMBANG_PERUBAHAN_COUNTS
      ) {

        Serial.println(
          F("C1 tidak valid / tidak stabil, kembali menunggu acuan.")
        );

        pindah(ST_TUNGGU_ACUAN);
        break;
      }

      // K = (C1 - C0) / massa acuan
      faktorKalibrasi =
        perubahanCounts / MASSA_ACUAN_G;

      Serial.print(F("Faktor K = "));
      Serial.print(faktorKalibrasi, 4);
      Serial.println(F(" counts/g"));

      pindah(ST_KAL_OK);

      break;
    }

    // -------------------------------------------------
    // CAL OK
    // -------------------------------------------------
    case ST_KAL_OK:

      if (
        millis() - waktuStatus >=
        WAKTU_TAMPIL_CAL_MS
      ) {

        pindah(ST_UKUR);
      }

      break;

    // -------------------------------------------------
    // MENUNGGU ACUAN
    // -------------------------------------------------
    case ST_TUNGGU_ACUAN:

      // Tidak digunakan pada mode RAW.
      // Jika state ini tercapai secara tidak sengaja,
      // kembali ke mode RAW.
      pindah(ST_UKUR);

      break;

    // -------------------------------------------------
    // ERROR
    // -------------------------------------------------
    case ST_ERROR:

      if (
        millis() - waktuStatus >=
        WAKTU_COBA_ULANG_MS
      ) {

        waktuStatus = millis();

        if (timbangan.is_ready()) {

          Serial.println(
            F("HX711 kembali merespons, mengulang dari awal.")
          );

          pindah(ST_STABILISASI);
        }
      }

      break;
  }
}