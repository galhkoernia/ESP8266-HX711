import argparse
import csv
import math
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import serial


DEFAULT_OUTPUT = (
    Path(__file__).resolve().parent.parent / "data" / "raw_data.csv"
)
CSV_FIELDS = ["timestamp", "raw_value", "sample_index", "session_id"]


def parse_raw_value(line):
    label, separator, value = line.partition("=")
    if not separator or label.strip() != "RAW":
        return None

    try:
        raw_value = float(value.strip())
    except ValueError as error:
        raise ValueError(f"Invalid RAW value: {line}") from error

    if not math.isfinite(raw_value):
        raise ValueError(f"Invalid RAW value: {line}")

    return raw_value


def parse_args():
    parser = argparse.ArgumentParser(
        description="Record neutral RAW readings from the ESP8266 serial stream."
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


def main():
    args = parse_args()
    output_file = args.output.expanduser().resolve()
    output_file.parent.mkdir(parents=True, exist_ok=True)

    if output_file.exists() and output_file.stat().st_size:
        with output_file.open(newline="", encoding="utf-8") as csv_file:
            existing_fields = next(csv.reader(csv_file), [])
        if existing_fields != CSV_FIELDS:
            raise SystemExit(
                f"ERROR: Existing CSV has an incompatible header: {output_file}"
            )

    session_id = str(uuid.uuid4())
    rows_written = 0

    print("=" * 50)
    print(" ESP8266 HX711 RAW SERIAL LOGGER")
    print("=" * 50)
    print(f"Port     : {args.port}")
    print(f"Baudrate : {args.baudrate}")
    print(f"Output   : {output_file}")
    print(f"Session  : {session_id}")
    print()
    print("Tutup Arduino Serial Monitor sebelum menjalankan.")
    print("Ctrl+C untuk menghentikan recording.")
    print()

    try:
        ser = serial.Serial(args.port, args.baudrate, timeout=1)
    except serial.SerialException as error:
        print("ERROR: Serial port tidak bisa dibuka.")
        print(error)
        raise SystemExit(1) from error

    time.sleep(2)

    try:
        with output_file.open("a", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
            if output_file.stat().st_size == 0:
                writer.writeheader()
                csv_file.flush()

            try:
                while True:
                    raw_line = ser.readline()
                    if not raw_line:
                        continue

                    line = raw_line.decode("utf-8", errors="replace").strip()
                    try:
                        raw_value = parse_raw_value(line)
                    except ValueError as error:
                        print(f"WARNING: {error}")
                        continue

                    if raw_value is None:
                        continue

                    rows_written += 1
                    writer.writerow(
                        {
                            "timestamp": datetime.now(timezone.utc).isoformat(
                                timespec="milliseconds"
                            ),
                            "raw_value": f"{raw_value:.1f}",
                            "sample_index": rows_written,
                            "session_id": session_id,
                        }
                    )
                    csv_file.flush()
                    print(f"{rows_written:>6} | RAW = {raw_value:.1f}")

            except KeyboardInterrupt:
                print("\nRecording stopped.")
    finally:
        ser.close()

    print(f"\nRows saved: {rows_written}")
    print(f"CSV file : {output_file}")


if __name__ == "__main__":
    main()
