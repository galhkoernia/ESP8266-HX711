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
// HX711
// =====================================================

HX711 timbangan;

// =====================================================
// PARAMETER SAMPLING
// =====================================================

const byte SAMPEL_KALIBRASI = 20;
const byte SAMPEL_UKUR      = 5;

// =====================================================
// TIMEOUT
// =====================================================

const unsigned long TIMEOUT_AWAL_MS       = 3000UL;
const unsigned long TIMEOUT_DATA_MS       = 1000UL;
const unsigned long WAKTU_STABILISASI_MS  = 2000UL;
const unsigned long WAKTU_COBA_ULANG_MS   = 1000UL;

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
  ST_TUNGGU_KALIBRASI,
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
// VARIABEL TARE & KALIBRASI
// =====================================================

// C0 = ADC ketika kondisi tanpa beban
float titikNol = 0.0f;

// K = counts per gram
float faktorKalibrasi = 0.0f;

// Massa yang DIMASUKKAN USER hanya saat kalibrasi
float massaKalibrasi = 0.0f;

bool sudahTare = false;
bool sudahKalibrasi = false;

// =====================================================
// BUFFER INPUT SERIAL
// =====================================================

String inputSerial = "";

// =====================================================
// OLED GENERIC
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
  display.print(F("HX711"));

  display.setTextSize(2);

  display.setCursor(0, 18);
  display.print(F("Kirim Z"));

  display.setTextSize(1);

  display.setCursor(0, 48);
  display.print(F("Tanpa beban"));

  display.display();
}

// =====================================================
// OLED TUNGGU MASSA KALIBRASI
// =====================================================

void tampilTungguKalibrasi() {

  if (!oledSiap) {
    return;
  }

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);

  display.setCursor(0, 0);
  display.print(F("ZERO BERHASIL"));

  display.setCursor(0, 20);
  display.print(F("Masukkan massa"));

  display.setCursor(0, 35);
  display.print(F("kalibrasi via"));

  display.setCursor(0, 50);
  display.print(F("Serial Monitor"));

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
  display.print(F("KALIBRASI"));

  display.setCursor(0, 18);
  display.print(F("Massa: "));

  display.print(
    massaKalibrasi,
    1
  );

  display.print(F(" g"));

  display.setCursor(0, 38);
  display.print(F("Mengambil ADC..."));

  display.display();
}

// =====================================================
// OLED KALIBRASI BERHASIL
// =====================================================

void tampilKalibrasiOK() {

  if (!oledSiap) {
    return;
  }

  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  display.setTextSize(1);

  display.setCursor(0, 0);
  display.print(F("KALIBRASI OK"));

  display.setCursor(0, 18);
  display.print(F("K = "));

  display.print(
    faktorKalibrasi,
    2
  );

  display.print(
    F(" c/g")
  );

  display.setCursor(0, 40);
  display.print(F("Mode ukur"));

  display.display();
}

// =====================================================
// OLED MASSA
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
// BACA RATA-RATA RAW + SPREAD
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

    if (
      !timbangan.wait_ready_timeout(
        TIMEOUT_DATA_MS
      )
    ) {

      return false;
    }

    long nilai =
      timbangan.read();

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

  hasil =
    total /
    jumlahSampel;

  sebaran =
    (float)(
      nilaiMaks -
      nilaiMin
    );

  return true;
}

// =====================================================
// BACA INPUT MASSA DARI SERIAL
// =====================================================

bool bacaMassaSerial() {

  while (
    Serial.available() > 0
  ) {

    char c =
      Serial.read();

    if (
      c == '\n' ||
      c == '\r'
    ) {

      if (
        inputSerial.length() == 0
      ) {

        continue;
      }

      float nilai =
        inputSerial.toFloat();

      inputSerial = "";

      if (
        nilai <= 0.0f
      ) {

        Serial.println();

        Serial.println(
          F("Massa tidak valid.")
        );

        Serial.println(
          F("Masukkan angka > 0, contoh: 100")
        );

        return false;
      }

      massaKalibrasi =
        nilai;

      return true;
    }

    if (
      isDigit(c) ||
      c == '.' ||
      c == ','
    ) {

      if (c == ',') {
        c = '.';
      }

      inputSerial += c;
    }
  }

  return false;
}

// =====================================================
// PINDAH STATE
// =====================================================

void pindah(
  Status baru
) {

  status = baru;

  waktuStatus =
    millis();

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
        F("Pastikan load cell tanpa beban.")
      );

      Serial.println(
        F("Pastikan mekanik stabil.")
      );

      Serial.println(
        F("Kirim 'z' untuk mengambil C0.")
      );

      Serial.println(
        F("================================")
      );

      break;

    // -------------------------------------------------
    // TUNGGU MASSA KALIBRASI
    // -------------------------------------------------

    case ST_TUNGGU_KALIBRASI:

      tampilTungguKalibrasi();

      Serial.println();
      Serial.println(
        F("================================")
      );

      Serial.println(
        F("TAHAP 2 - KALIBRASI")
      );

      Serial.println(
        F("Pasang beban yang nilainya diketahui.")
      );

      Serial.println(
        F("Masukkan massa AKTUAL dalam gram.")
      );

      Serial.println(
        F("Contoh beban 100 g -> ketik: 100")
      );

      Serial.println(
        F("Tekan ENTER.")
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
        F("Mengambil pembacaan beban...")
      );

      break;

    // -------------------------------------------------
    // KALIBRASI OK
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
        F("Massa kalibrasi = ")
      );

      Serial.print(
        massaKalibrasi,
        2
      );

      Serial.println(
        F(" g")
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
        F("Sekarang tidak ada massa acuan.")
      );

      Serial.println(
        F("Pasang beban apa pun untuk diukur.")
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
        F("Beban bebas.")
      );

      Serial.println(
        F("Konversi ADC -> gram aktif.")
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
    F("KALIBRASI DINAMIS")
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
  // MULAI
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
    // STABILISASI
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
        millis() -
        waktuStatus >=
        WAKTU_STABILISASI_MS
      ) {

        pindah(
          ST_TARE
        );
      }

      break;

    // =================================================
    // TARE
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
            F("Mengambil titik nol...")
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
          // Validasi kestabilan TARE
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
              F("Jaga load cell kosong dan stabil.")
            );

            Serial.println(
              F("Kirim 'z' untuk mencoba lagi.")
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
            2
          );

          Serial.println(
            F(" counts")
          );

          Serial.print(
            F("Spread C0 = ")
          );

          Serial.print(
            sebaran,
            0
          );

          Serial.println(
            F(" counts")
          );

          pindah(
            ST_TUNGGU_KALIBRASI
          );
        }
      }

      break;

    // =================================================
    // MENUNGGU MASSA KALIBRASI
    // =================================================

    case ST_TUNGGU_KALIBRASI:

      // ------------------------------------------------
      // User mengetik massa aktual, contoh:
      //
      // 100
      //
      // Tidak ada nilai massa hardcoded.
      // ------------------------------------------------

      if (
        bacaMassaSerial()
      ) {

        Serial.println();

        Serial.print(
          F("Massa kalibrasi = ")
        );

        Serial.print(
          massaKalibrasi,
          2
        );

        Serial.println(
          F(" g")
        );

        Serial.println();

        Serial.println(
          F("Pastikan beban sudah terpasang.")
        );

        Serial.println(
          F("Tunggu beban stabil.")
        );

        Serial.println(
          F("Mengambil data kalibrasi...")
        );

        pindah(
          ST_KALIBRASI
        );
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

      float c1 =
        rata;

      float perubahanCounts =
        c1 -
        titikNol;

      // -----------------------------------------------
      // Tampilkan hasil
      // -----------------------------------------------

      Serial.println();

      Serial.println(
        F("HASIL PEMBACAAN KALIBRASI")
      );

      Serial.print(
        F("C0 = ")
      );

      Serial.print(
        titikNol,
        2
      );

      Serial.println(
        F(" counts")
      );

      Serial.print(
        F("C1 = ")
      );

      Serial.print(
        c1,
        2
      );

      Serial.println(
        F(" counts")
      );

      Serial.print(
        F("C1 - C0 = ")
      );

      Serial.print(
        perubahanCounts,
        2
      );

      Serial.println(
        F(" counts")
      );

      Serial.print(
        F("Massa aktual = ")
      );

      Serial.print(
        massaKalibrasi,
        2
      );

      Serial.println(
        F(" g")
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
      // Cek perubahan
      // -----------------------------------------------

      if (
        fabs(perubahanCounts) < 1.0f
      ) {

        Serial.println();

        Serial.println(
          F("ERROR: Tidak ada perubahan ADC.")
        );

        Serial.println(
          F("Pastikan beban benar-benar memberikan gaya.")
        );

        pindah(
          ST_TUNGGU_KALIBRASI
        );

        break;
      }

      // -----------------------------------------------
      // Spread hanya warning
      //
      // Tidak langsung menggagalkan kalibrasi.
      // -----------------------------------------------

      if (
        sebaran >
        BATAS_SPREAD_COUNTS
      ) {

        Serial.println();

        Serial.print(
          F("PERINGATAN: Spread C1 = ")
        );

        Serial.print(
          sebaran,
          0
        );

        Serial.println(
          F(" counts.")
        );

        Serial.println(
          F("Kalibrasi tetap dilanjutkan.")
        );
      }

      // -----------------------------------------------
      // HITUNG K
      //
      // K = Delta ADC / massa aktual
      //
      // Contoh:
      //
      // Delta ADC = 49242
      // massa     = 100 g
      //
      // K = 492.42 counts/g
      // -----------------------------------------------

      faktorKalibrasi =
        perubahanCounts /
        massaKalibrasi;

      // -----------------------------------------------
      // Validasi K
      // -----------------------------------------------

      if (
        fabs(faktorKalibrasi) < 0.000001f
      ) {

        Serial.println();

        Serial.println(
          F("ERROR: Faktor kalibrasi tidak valid.")
        );

        pindah(
          ST_TUNGGU_KALIBRASI
        );

        break;
      }

      sudahKalibrasi =
        true;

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
        6
      );

      Serial.println(
        F(" counts/g")
      );

      Serial.println(
        F("================================")
      );

      pindah(
        ST_KAL_OK
      );

      break;
    }

    // =================================================
    // KALIBRASI OK
    // =================================================

    case ST_KAL_OK:

      if (
        millis() -
        waktuStatus >=
        WAKTU_STABILISASI_MS
      ) {

        Serial.println();

        Serial.println(
          F("Lepaskan beban kalibrasi jika ingin menguji beban lain.")
        );

        Serial.println(
          F("Sistem masuk mode pengukuran.")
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

      // -----------------------------------------------
      // Pastikan sudah dikalibrasi
      // -----------------------------------------------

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
      // Interval pengukuran
      // -----------------------------------------------

      if (
        millis() -
        waktuUkurTerakhir <
        INTERVAL_UKUR_MS
      ) {

        break;
      }

      waktuUkurTerakhir =
        millis();

      // -----------------------------------------------
      // Baca ADC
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
      // KONVERSI ADC -> GRAM
      //
      // massa = (ADC - C0) / K
      //
      // Tidak ada massa acuan di sini.
      // Beban boleh berapa pun.
      // -----------------------------------------------

      float massaGram =
        (
          rata -
          titikNol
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

      Serial.print(
        F(" g | Spread = ")
      );

      Serial.print(
        sebaran,
        0
      );

      Serial.println(
        F(" counts")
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
        millis() -
        waktuStatus >=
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
            F("Mengulang proses.")
          );

          sudahTare =
            false;

          sudahKalibrasi =
            false;

          titikNol =
            0.0f;

          faktorKalibrasi =
            0.0f;

          massaKalibrasi =
            0.0f;

          inputSerial =
            "";

          pindah(
            ST_STABILISASI
          );
        }
      }

      break;
  }
}