// =====================================================
// ESP8266 + HX711 + LOAD CELL + OLED
// FLEXIBLE LOAD CALIBRATION (massa referensi via Serial)
// =====================================================
//
// WORKFLOW:
//  1. Upload firmware, ESP8266 restart.
//  2. Pastikan load cell KOSONG.
//  3. ESP8266 melakukan TARE  -> RAW_0.
//  4. Buka Serial Monitor (115200 baud, line ending
//     "Newline" atau "Both NL & CR"), masukkan massa
//     referensi (gram), tekan ENTER.
//  5. Letakkan massa referensi, tekan ENTER.
//  6. ESP8266 menghitung  C = (RAW_ref - RAW_0) / m_ref
//     lalu memverifikasi terhadap massa referensi.
//  7. Sistem masuk mode pengukuran (output CSV).
//  8. TUTUP Serial Monitor, jalankan Python logger pada
//     COM port yang sama.
//
// CATATAN:
//  - Serial INPUT hanya dipakai saat kalibrasi (startup).
//    Pada mode pengukuran, Serial hanya OUTPUT.
//  - Massa referensi BUKAN batas pengukuran.
//  - Calibration factor BERTANDA (tidak pakai abs()).
// =====================================================

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "HX711.h"

// =====================================================
// OLED CONFIGURATION
// =====================================================

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET    -1
#define OLED_ADDRESS 0x3C

Adafruit_SSD1306 display(
  SCREEN_WIDTH,
  SCREEN_HEIGHT,
  &Wire,
  OLED_RESET
);

// ESP8266 NodeMCU
#define OLED_SDA D2   // GPIO4
#define OLED_SCL D1   // GPIO5


// =====================================================
// HX711 CONFIGURATION
// =====================================================

#define HX711_DOUT D6  // GPIO12
#define HX711_SCK  D5  // GPIO14

HX711 scale;


// =====================================================
// CALIBRATION CONFIGURATION
// =====================================================
//
// Massa referensi TIDAK lagi hardcoded.
// Nilainya dimasukkan pengguna lewat Serial Monitor
// saat startup (100, 250, 500, 1000, 1500, dst).
//
// Massa ini HANYA dipakai untuk mencari calibration
// factor. Setelah itu beban yang diukur boleh berapa
// saja selama masih dalam kapasitas load cell.
// =====================================================

// Jumlah pembacaan saat TARE
const int TARE_SAMPLES = 50;

// Jumlah pembacaan saat mencari calibration factor
const int CALIBRATION_SAMPLES = 50;

// Jumlah pembacaan pengukuran normal
const int READING_SAMPLES = 10;

// Selisih RAW minimum (count) agar kalibrasi dianggap valid.
// Di bawah ini, beban kemungkinan belum terpasang / wiring bermasalah.
const long MIN_RAW_DIFF = 100;

// Jeda agar beban referensi stabil setelah ENTER (ms)
const unsigned long SETTLE_TIME_MS = 2000;


// -----------------------------------------------------
// ZERO THRESHOLD
// -----------------------------------------------------
//
// Hanya nilai sangat kecil di sekitar nol yang
// dianggap sebagai noise.
//
// Contoh:
// +0.5 g -> 0 g
// -0.7 g -> 0 g
//
// Tetapi:
// -20 g TIDAK akan diubah menjadi 0.
// -----------------------------------------------------

const float ZERO_THRESHOLD = 1.0;


// =====================================================
// GLOBAL VARIABLE
// =====================================================

float calibrationFactor = 0.0;   // C (count/gram), BERTANDA

long tareOffset = 0;             // RAW_0

float referenceMass = 0.0;       // m_ref (gram), dari Serial


// =====================================================
// OLED DISPLAY FUNCTION
// =====================================================

void showOLED(
  const char* title,
  const char* line1 = "",
  const char* line2 = ""
) {

  display.clearDisplay();

  display.setTextColor(
    SSD1306_WHITE
  );

  // -------------------------
  // TITLE
  // -------------------------

  display.setTextSize(2);

  display.setCursor(0, 0);

  display.println(title);


  // -------------------------
  // LINE 1
  // -------------------------

  display.setTextSize(1);

  if (strlen(line1) > 0) {

    display.setCursor(0, 30);

    display.println(line1);
  }


  // -------------------------
  // LINE 2
  // -------------------------

  if (strlen(line2) > 0) {

    display.setCursor(0, 45);

    display.println(line2);
  }


  display.display();
}


// =====================================================
// SERIAL INPUT HELPERS (hanya dipakai saat kalibrasi)
// =====================================================

// Buang sisa karakter di buffer Serial (mis. '\n' dari CR+LF)
void flushSerialInput() {

  delay(50);

  while (Serial.available()) {
    Serial.read();
  }
}


// Baca satu baris (diakhiri '\n' atau '\r'). Blocking.
// Baris kosong (hanya ENTER) menghasilkan string kosong.
void readSerialLine(char* buffer, size_t size) {

  size_t index = 0;

  flushSerialInput();

  while (true) {

    while (Serial.available()) {

      char c = Serial.read();

      if (c == '\n' || c == '\r') {

        buffer[index] = '\0';

        flushSerialInput();

        return;
      }

      if (index < size - 1) {

        buffer[index++] = c;
      }
    }

    delay(10);   // yield agar watchdog ESP8266 aman
  }
}


// Tunggu pengguna menekan ENTER
void waitForEnter() {

  char dummy[16];

  readSerialLine(dummy, sizeof(dummy));
}


// Minta massa referensi (gram) sampai input valid (> 0)
float readReferenceMass() {

  char buffer[24];

  while (true) {

    Serial.println("Masukkan massa referensi (gram):");
    Serial.print("> ");

    readSerialLine(buffer, sizeof(buffer));

    Serial.println(buffer);

    // izinkan koma desimal: 250,5 -> 250.5
    for (size_t i = 0; buffer[i] != '\0'; i++) {
      if (buffer[i] == ',') buffer[i] = '.';
    }

    char* endPtr;

    double value = strtod(buffer, &endPtr);

    bool valid =
      (endPtr != buffer) &&      // ada angka
      (*endPtr == '\0') &&       // tidak ada sisa karakter
      (value > 0.0);             // massa harus positif

    if (valid) {

      return (float)value;
    }

    Serial.println(
      "Input tidak valid. Masukkan angka > 0, contoh: 500"
    );
    Serial.println();
  }
}


// =====================================================
// SETUP
// =====================================================

void setup() {

  // ===================================================
  // SERIAL
  // ===================================================

  Serial.begin(115200);

  delay(1000);


  Serial.println();
  Serial.println("========================================");
  Serial.println(" ESP8266 + HX711 + LOAD CELL");
  Serial.println(" FLEXIBLE LOAD CALIBRATION");
  Serial.println("========================================");


  // ===================================================
  // OLED INITIALIZATION
  // ===================================================

  Wire.begin(
    OLED_SDA,
    OLED_SCL
  );


  if (!display.begin(
        SSD1306_SWITCHCAPVCC,
        OLED_ADDRESS
      )) {

    Serial.println("OLED : GAGAL");

    while (true) {
      delay(100);
    }
  }


  Serial.println("OLED : OK");


  showOLED(
    "LOAD CELL",
    "Initializing..."
  );


  delay(1000);


  // ===================================================
  // HX711 INITIALIZATION
  // ===================================================

  scale.begin(
    HX711_DOUT,
    HX711_SCK
  );


  Serial.println("HX711 : INITIALIZING");


  showOLED(
    "HX711",
    "Initializing..."
  );


  // ===================================================
  // WAIT FOR HX711
  // ===================================================

  unsigned long startTime = millis();


  while (!scale.is_ready()) {

    if (millis() - startTime > 5000) {

      Serial.println("HX711 : GAGAL");


      showOLED(
        "HX711",
        "NOT READY"
      );


      while (true) {
        delay(100);
      }
    }


    delay(100);
  }


  Serial.println("HX711 : OK");


  // ===================================================
  // TARE / ZERO CALIBRATION
  //
  // RAW_0 = RAW saat tanpa beban
  // ===================================================

  Serial.println();
  Serial.println("========================================");
  Serial.println(" HX711 LOAD CELL CALIBRATION");
  Serial.println("========================================");
  Serial.println();

  Serial.println(
    "Pastikan load cell TANPA BEBAN."
  );

  Serial.println(
    "Jangan menyentuh load cell."
  );

  Serial.println(
    "Tare dimulai dalam 3 detik..."
  );


  showOLED(
    "TARE",
    "Remove all load",
    "Starting..."
  );


  delay(3000);


  Serial.println(
    "Melakukan tare..."
  );


  scale.tare(
    TARE_SAMPLES
  );


  tareOffset =
    scale.get_offset();


  Serial.println(
    "Tare selesai."
  );

  Serial.println();

  Serial.print(
    "RAW offset: "
  );

  Serial.println(
    tareOffset
  );

  Serial.println();


  // ===================================================
  // CALIBRATION LOOP
  //
  // Mengulang dari input massa jika sinyal RAW terlalu
  // kecil (beban belum terpasang / wiring bermasalah).
  // ===================================================

  long rawLoaded = 0;
  long rawDifference = 0;

  bool calibrationOK = false;


  while (!calibrationOK) {

    // -------------------------------------------------
    // 1. INPUT MASSA REFERENSI
    // -------------------------------------------------

    showOLED(
      "REF MASS",
      "Input in Serial",
      "Monitor (gram)"
    );


    referenceMass =
      readReferenceMass();


    Serial.println();

    Serial.print(
      "Massa referensi: "
    );

    Serial.print(
      referenceMass,
      2
    );

    Serial.println(
      " g"
    );

    Serial.println();


    // -------------------------------------------------
    // 2. LETAKKAN MASSA REFERENSI, TUNGGU ENTER
    // -------------------------------------------------

    Serial.print(
      "Letakkan massa referensi "
    );

    Serial.print(
      referenceMass,
      2
    );

    Serial.println(
      " g pada load cell."
    );

    Serial.println(
      "Pastikan posisi stabil."
    );

    Serial.println();

    Serial.println(
      "Tekan ENTER untuk melanjutkan."
    );


    char referenceText[24];

    snprintf(
      referenceText,
      sizeof(referenceText),
      "%.1f gram",
      referenceMass
    );


    showOLED(
      "CALIBRATE",
      "Place reference:",
      referenceText
    );


    waitForEnter();


    Serial.println(
      "Menunggu beban stabil..."
    );

    delay(SETTLE_TIME_MS);


    // -------------------------------------------------
    // 3. BACA RAW_ref
    // -------------------------------------------------

    Serial.println(
      "Membaca load cell..."
    );


    rawLoaded =
      scale.read_average(
        CALIBRATION_SAMPLES
      );


    rawDifference =
      rawLoaded - tareOffset;


    Serial.print(
      "RAW reference: "
    );

    Serial.println(
      rawLoaded
    );

    Serial.print(
      "RAW difference: "
    );

    Serial.println(
      rawDifference
    );


    // -------------------------------------------------
    // 4. CEK SINYAL
    // -------------------------------------------------

    if (labs(rawDifference) < MIN_RAW_DIFF) {

      Serial.println();
      Serial.println(
        "ERROR: perubahan RAW terlalu kecil."
      );

      Serial.println(
        "Pastikan massa terpasang dan periksa wiring."
      );

      Serial.println(
        "Mengulang input massa referensi..."
      );

      Serial.println();


      showOLED(
        "ERROR",
        "No load signal",
        "Retrying..."
      );


      delay(2000);

      continue;
    }


    calibrationOK = true;
  }


  // ===================================================
  // CALCULATE SIGNED CALIBRATION FACTOR
  //
  //   C = (RAW_ref - RAW_0) / m_ref
  //
  // Jangan menggunakan abs().
  //
  // RAW_ref > RAW_0  -> C positif
  // RAW_ref < RAW_0  -> C negatif
  //
  // Keduanya VALID.
  // ===================================================

  calibrationFactor =
    (float)rawDifference /
    referenceMass;


  Serial.println();

  Serial.print(
    "Calibration factor: "
  );

  Serial.print(
    calibrationFactor,
    4
  );

  Serial.println(
    " count/g"
  );


  // ===================================================
  // APPLY CALIBRATION
  //
  // Setelah ini:
  //   get_units() = (RAW - RAW_0) / C
  // ===================================================

  Serial.println();
  Serial.println(
    "Menggunakan calibration factor..."
  );


  scale.set_scale(
    calibrationFactor
  );


  // ===================================================
  // VERIFIKASI MASSA REFERENSI
  // ===================================================

  delay(500);


  float testWeight =
    scale.get_units(
      READING_SAMPLES
    );


  float calibrationError =
    testWeight -
    referenceMass;


  float calibrationErrorPercent =
    (
      calibrationError /
      referenceMass
    ) * 100.0;


  Serial.println();
  Serial.println(
    "Verifikasi massa referensi:"
  );

  Serial.print(
    "Measured: "
  );

  Serial.print(
    testWeight,
    2
  );

  Serial.println(
    " g"
  );


  Serial.print(
    "Reference: "
  );

  Serial.print(
    referenceMass,
    2
  );

  Serial.println(
    " g"
  );


  Serial.print(
    "Error: "
  );

  Serial.print(
    calibrationError,
    2
  );

  Serial.println(
    " g"
  );


  Serial.print(
    "Error: "
  );

  Serial.print(
    calibrationErrorPercent,
    2
  );

  Serial.println(
    " %"
  );


  // ===================================================
  // REMOVE REFERENCE LOAD + ZERO TEST
  // ===================================================

  Serial.println();
  Serial.println(
    "Lepaskan massa referensi. Menunggu 3 detik..."
  );


  showOLED(
    "ZERO TEST",
    "Remove reference",
    "Wait..."
  );


  delay(3000);


  float zeroWeight =
    scale.get_units(
      READING_SAMPLES
    );


  Serial.print(
    "Zero measurement: "
  );

  Serial.print(
    zeroWeight,
    2
  );

  Serial.println(
    " g"
  );


  // ===================================================
  // READY FOR FREE MEASUREMENT
  // ===================================================

  Serial.println();
  Serial.println("========================================");
  Serial.println(" Calibration selesai.");
  Serial.println(" SYSTEM READY");
  Serial.println("========================================");

  Serial.println(
    "Beban pengukuran sekarang BEBAS."
  );

  Serial.println(
    "Tutup Serial Monitor, lalu jalankan Python logger."
  );


  showOLED(
    "READY",
    "Load measurement",
    "Free load"
  );


  delay(2000);


  // ===================================================
  // CSV START MARKER
  // ===================================================

  Serial.println(
    "CSV_START"
  );


  Serial.println(
    "timestamp_ms,weight_g"
  );
}


// =====================================================
// LOOP
// =====================================================

void loop() {

  // ===================================================
  // CHECK HX711
  // ===================================================

  if (!scale.is_ready()) {

    Serial.println(
      "HX711 : NOT READY"
    );


    showOLED(
      "HX711",
      "NOT READY"
    );


    delay(500);

    return;
  }


  // ===================================================
  // READ WEIGHT
  //
  // m = (RAW - RAW_0) / C
  // ===================================================

  float weight =
    scale.get_units(
      READING_SAMPLES
    );


  // ===================================================
  // ZERO DEAD BAND
  //
  // Hanya noise kecil yang dihilangkan.
  // Nilai negatif yang signifikan tetap ditampilkan.
  // ===================================================

  if (
    weight > -ZERO_THRESHOLD &&
    weight < ZERO_THRESHOLD
  ) {

    weight = 0.0;
  }


  // ===================================================
  // SERIAL CSV OUTPUT
  // ===================================================

  Serial.print(
    millis()
  );

  Serial.print(",");

  Serial.println(
    weight,
    2
  );


  // ===================================================
  // OLED OUTPUT
  // ===================================================

  display.clearDisplay();

  display.setTextColor(
    SSD1306_WHITE
  );


  // -------------------------
  // TITLE
  // -------------------------

  display.setTextSize(1);

  display.setCursor(0, 0);

  display.println(
    "WEIGHT"
  );


  // -------------------------
  // WEIGHT VALUE
  //
  // >= 1000 g: tanpa desimal agar muat di layar
  // -------------------------

  display.setTextSize(3);

  display.setCursor(0, 18);

  display.print(
    weight,
    (fabs(weight) >= 1000.0) ? 0 : 1
  );


  // -------------------------
  // UNIT
  // -------------------------

  display.setTextSize(1);

  display.setCursor(110, 30);

  display.println(
    "g"
  );


  display.display();


  // ===================================================
  // UPDATE RATE
  // ===================================================

  // 500 ms = sekitar 2 data/second

  delay(500);
}