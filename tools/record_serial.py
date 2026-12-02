import argparse
import csv
import math
import re
import threading
import time
from pathlib import Path

import serial


DEFAULT_OUTPUT = (
    Path(__file__).resolve().parent.parent / "data" / "raw_data_v2.csv"
)
CSV_FIELDS = ["timestamp_ms", "raw", "weight_g"]
CALIBRATION_SUCCESS_TEXT = "KALIBRASI BERHASIL"
MEASUREMENT_PATTERN = re.compile(
    r"^ADC\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)"
    r"\s*counts\s*\|\s*Massa\s*=\s*"
    r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*g"
    r"(?:\s*\|\s*Spread\s*=\s*"
    r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\s*counts)?$",
    re.IGNORECASE,
)


def parse_measurement_line(line):
    match = MEASUREMENT_PATTERN.fullmatch(line.strip())
    if match is None:
        return None
    try:
        raw_value, mass_g = (float(value) for value in match.groups())
    except ValueError:
        return None

    if not math.isfinite(raw_value) or not math.isfinite(mass_g):
        return None
    return raw_value, mass_g


def parse_args():
    parser = argparse.ArgumentParser(
        description="Record calibrated ESP8266 measurements to CSV."
    )
    parser.add_argument("--port", default="COM4", help="Serial port (default: COM4)")
    parser.add_argument(
        "--baudrate", type=int, default=115200, help="Serial baud rate"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output CSV path (default: {DEFAULT_OUTPUT})",
    )
    return parser.parse_args()


def forward_commands(ser):
    while True:
        try:
            command = input()
        except EOFError:
            return

        command = command.strip().lower()
        if not command:
            continue
        if command == "z":
            payload = b"z"
            message = "[TX] z dikirim ke ESP8266."
        elif re.fullmatch(r"(?:\d+(?:[.,]\d*)?|[.,]\d+)", command):
            mass_g = float(command.replace(",", "."))
            if not math.isfinite(mass_g) or mass_g <= 0:
                print("[INPUT] Massa kalibrasi harus lebih besar dari 0 gram.")
                continue
            payload = (command.replace(",", ".") + "\n").encode("ascii")
            message = (
                f"[TX] Massa kalibrasi {mass_g:g} g dikirim ke ESP8266."
            )
        else:
            print("[INPUT] Masukkan z untuk tare atau massa gram, contoh: 100.")
            continue

        try:
            ser.write(payload)
        except (serial.SerialException, OSError) as error:
            print(f"[SERIAL ERROR] Gagal mengirim perintah: {error}")
            return

        print(message)


def validate_output_header(output_file):
    if not output_file.exists() or output_file.stat().st_size == 0:
        return

    with output_file.open(newline="", encoding="utf-8") as csv_file:
        existing_fields = next(csv.reader(csv_file), [])
    if existing_fields != CSV_FIELDS:
        raise SystemExit(
            "ERROR: Existing CSV header is incompatible; "
            f"found {','.join(existing_fields) or '(empty)'}, expected "
            f"{','.join(CSV_FIELDS)}. Existing data was not changed: "
            f"{output_file}"
        )


def main():
    args = parse_args()
    output_file = args.output.expanduser().resolve()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    validate_output_header(output_file)

    rows_written = 0

    print("=" * 50)
    print(" ESP8266 HX711 REAL-TIME LOGGER")
    print("=" * 50)
    print(f"Port     : {args.port}")
    print(f"Baudrate : {args.baudrate}")
    print(f"Output   : {output_file}")
    print()
    print("Ctrl+C untuk menghentikan recording.")
    print()

    try:
        ser = serial.Serial(args.port, args.baudrate, timeout=1)
    except (serial.SerialException, OSError) as error:
        print("ERROR: Serial port tidak bisa dibuka.")
        print(error)
        raise SystemExit(1) from error

    try:
        with output_file.open("a", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            if output_file.stat().st_size == 0:
                writer.writerow(CSV_FIELDS)
                csv_file.flush()

            print("[WAIT] Menunggu kalibrasi ESP8266...")
            print(
                "[INPUT] Ketik z untuk tare, lalu masukkan massa kalibrasi "
                "aktual dalam gram, contoh: 100."
            )
            time.sleep(2)
            threading.Thread(
                target=forward_commands,
                args=(ser,),
                daemon=True,
            ).start()

            recording = False
            try:
                while True:
                    try:
                        raw_line = ser.readline()
                    except (serial.SerialException, OSError) as error:
                        print(f"\n[SERIAL ERROR] Koneksi serial terputus: {error}")
                        break

                    if not raw_line:
                        continue

                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not recording:
                        if line.casefold() != CALIBRATION_SUCCESS_TEXT.casefold():
                            continue
                        recording = True
                        print(
                            "[CALIBRATED] Firmware melaporkan kalibrasi berhasil."
                        )
                        print("[RECORDING] Mulai merekam data...")

                    measurement = parse_measurement_line(line)
                    if measurement is None:
                        continue

                    raw_value, mass_g = measurement
                    rows_written += 1
                    writer.writerow(
                        [
                            int(time.time() * 1000),
                            raw_value,
                            mass_g,
                        ]
                    )
                    csv_file.flush()
                    print(
                        f"[DATA] raw={raw_value:.1f} "
                        f"mass={mass_g:.1f} g"
                    )

            except KeyboardInterrupt:
                print("\nRecording stopped.")
            finally:
                csv_file.flush()
    finally:
        ser.close()

    print(f"\nRows saved: {rows_written}")
    print(f"CSV file : {output_file}")


if __name__ == "__main__":
    main()
