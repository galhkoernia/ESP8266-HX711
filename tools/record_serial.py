import csv
import serial
import time
from pathlib import Path

PORT = "COM4"
BAUDRATE = 115200
OUTPUT_FILE = Path(__file__).resolve().parent.parent / "data" / "load_cell_data.csv"

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

print("=" * 50)
print(" ESP8266 HX711 SERIAL CSV LOGGER")
print("=" * 50)
print(f"Port     : {PORT}")
print(f"Baudrate : {BAUDRATE}")
print(f"Output   : {OUTPUT_FILE}")
print()
print("Tutup Arduino Serial Monitor sebelum menjalankan.")
print("Ctrl+C untuk menghentikan recording.")
print()

try:
    ser = serial.Serial(PORT, BAUDRATE, timeout=1)
except serial.SerialException as e:
    print("ERROR: COM port tidak bisa dibuka.")
    print(e)
    raise SystemExit(1)

time.sleep(2)

recording = False
rows_written = 0

with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as csv_file:
    writer = csv.writer(csv_file)
    writer.writerow(["timestamp_ms", "weight_g"])

    try:
        while True:
            raw_line = ser.readline()
            if not raw_line:
                continue

            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line:
                continue

            if line == "CSV_START":
                recording = True
                print("CSV recording started.")
                continue

            if not recording:
                continue

            parts = line.split(",")
            if len(parts) != 2:
                continue

            try:
                timestamp_ms = int(parts[0])
                weight_g = float(parts[1])
            except ValueError:
                continue

            writer.writerow([timestamp_ms, f"{weight_g:.2f}"])
            csv_file.flush()

            rows_written += 1
            print(f"{timestamp_ms:>10} ms | {weight_g:>8.2f} g")

    except KeyboardInterrupt:
        print("\nRecording stopped.")

ser.close()

print(f"\nRows saved: {rows_written}")
print(f"CSV file : {OUTPUT_FILE}")
