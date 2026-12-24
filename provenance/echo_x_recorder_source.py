"""
ECHO-X v1.1 PC SERIAL RECORDER

ENVIRONMENT:
    Windows Python 3

PURPOSE:
    Records telemetry from the ESP32 and saves the dataset according
    to the DATA_ROLE marker emitted by the ESP32.

SUPPORTED ROLES:
    TRAINING
    INDEPENDENT_TEST

IMPORTANT:
    The recorder does NOT infer the experiment from the filename.
    It uses the explicit DATA_ROLE marker from the ESP32 stream.

    TRAINING:
        data/training/model_A_nominal_TIMESTAMP.csv

    INDEPENDENT_TEST:
        data/independent/model_B_test_TIMESTAMP.csv

Usage:
    python pc/echo_x_recorder.py

or:

    python pc/echo_x_recorder.py --port COM9
"""

import argparse
import csv
import os
import sys
from datetime import datetime


# ============================================================
# Serial dependency
# ============================================================

try:

    import serial
    from serial.tools import list_ports

except ImportError:

    print()
    print("ERROR: pyserial is not installed.")
    print("Run:")
    print("    pip install pyserial")
    print()

    sys.exit(1)


# ============================================================
# Configuration
# ============================================================

BAUD_RATE = 115200

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DATA_DIR = os.path.join(
    PROJECT_ROOT,
    "data"
)

COMPLETE_MARKER = "# EXPERIMENT_COMPLETE"

EXPECTED_HEADER = (
    "time_us,servo_deg,ax_g,ay_g,az_g,gx_dps,gy_dps,gz_dps"
)


# ============================================================
# Port selection
# ============================================================

def select_port(explicit_port):

    if explicit_port:

        return explicit_port

    ports = list(
        list_ports.comports()
    )

    if not ports:

        print(
            "ERROR: No serial ports found."
        )

        print(
            "Connect the ESP32 and try again."
        )

        sys.exit(1)

    if len(ports) == 1:

        print(
            "Auto-selected:",
            ports[0].device,
            "-",
            ports[0].description
        )

        return ports[0].device

    print()
    print(
        "Multiple serial ports found:"
    )

    for i, port in enumerate(ports):

        print(
            "  [{}] {} - {}".format(
                i,
                port.device,
                port.description
            )
        )

    choice = input(
        "Select port index: "
    ).strip()

    try:

        index = int(choice)

        return ports[index].device

    except (
        ValueError,
        IndexError
    ):

        print(
            "ERROR: Invalid port selection."
        )

        sys.exit(1)


# ============================================================
# Unique filename
# ============================================================

def unique_path(path):

    if not os.path.exists(path):

        return path

    base, extension = os.path.splitext(
        path
    )

    version = 2

    while True:

        candidate = "{}_v{}{}".format(
            base,
            version,
            extension
        )

        if not os.path.exists(candidate):

            return candidate

        version += 1


# ============================================================
# Data-role parser
# ============================================================

def parse_data_role(line):

    """
    Extract DATA_ROLE from either:

        # DATA_ROLE,TRAINING

    or:

        DATA_ROLE: TRAINING

    Returns:
        TRAINING
        INDEPENDENT_TEST
        None
    """

    stripped = line.strip()

    # --------------------------------------------------------
    # CSV-style marker
    # --------------------------------------------------------

    if stripped.startswith(
        "# DATA_ROLE,"
    ):

        value = stripped.split(
            ",",
            1
        )[1].strip()

        return value

    # --------------------------------------------------------
    # Human-readable marker
    # --------------------------------------------------------

    if stripped.startswith(
        "DATA_ROLE:"
    ):

        value = stripped.split(
            ":",
            1
        )[1].strip()

        return value

    return None


# ============================================================
# Filename configuration
# ============================================================

def get_output_configuration(
    data_role
):

    if data_role == "TRAINING":

        return (
            os.path.join(
                DATA_DIR,
                "training"
            ),
            "model_A_nominal"
        )

    if data_role == "INDEPENDENT_TEST":

        return (
            os.path.join(
                DATA_DIR,
                "independent"
            ),
            "model_B_test"
        )

    return (
        DATA_DIR,
        "echo_x_data"
    )


# ============================================================
# CSV validation
# ============================================================

def is_data_row(line):

    if line.startswith("#"):

        return False

    parts = line.split(",")

    if len(parts) != 8:

        return False

    try:

        for value in parts:

            float(value)

        return True

    except ValueError:

        return False


# ============================================================
# Recording
# ============================================================

def record(port_name):

    print()
    print("=" * 64)
    print("ECHO-X v1.1 SERIAL RECORDER")
    print("=" * 64)
    print(
        "Port:",
        port_name
    )
    print(
        "Baud:",
        BAUD_RATE
    )
    print()
    print(
        "IMPORTANT:"
    )
    print(
        "Keep only the intended ESP32 experiment active."
    )
    print("=" * 64)
    print()

    try:

        ser = serial.Serial(
            port_name,
            BAUD_RATE,
            timeout=2
        )

    except Exception as exc:

        print(
            "ERROR: Could not open serial port."
        )

        print(exc)

        sys.exit(1)

    lines = []

    data_role = None

    header_seen = False

    telemetry_rows = 0

    complete_seen = False

    experiment_started = False

    print(
        "Waiting for ESP32 experiment output..."
    )

    print()

    try:

        while True:

            raw = ser.readline()

            if not raw:

                continue

            try:

                line = raw.decode(
                    "utf-8",
                    errors="replace"
                ).strip()

            except Exception:

                continue

            if not line:

                continue

            print(line)

            lines.append(line)

            # ------------------------------------------------
            # Detect DATA_ROLE
            # ------------------------------------------------

            detected_role = parse_data_role(
                line
            )

            if detected_role is not None:

                data_role = detected_role

                print()
                print(
                    ">>> DETECTED DATA_ROLE:",
                    data_role
                )
                print()

            # ------------------------------------------------
            # Detect experiment identity
            # ------------------------------------------------

            if (
                "MODEL B INDEPENDENT TEST"
                in line
            ):

                experiment_started = True

            if (
                "MODEL A NOMINAL TRAINING"
                in line
            ):

                experiment_started = True

            # ------------------------------------------------
            # Detect CSV header
            # ------------------------------------------------

            if line == EXPECTED_HEADER:

                header_seen = True

                continue

            # ------------------------------------------------
            # Count actual telemetry rows
            # ------------------------------------------------

            if (
                header_seen
                and is_data_row(line)
            ):

                telemetry_rows += 1

            # ------------------------------------------------
            # Completion
            # ------------------------------------------------

            if line == COMPLETE_MARKER:

                complete_seen = True

                break

    except KeyboardInterrupt:

        print()
        print(
            "Recording interrupted by user."
        )

        ser.close()

        sys.exit(1)

    finally:

        if ser.is_open:

            ser.close()

    # ========================================================
    # Validate recording
    # ========================================================

    print()
    print("=" * 64)
    print("RECORDING SUMMARY")
    print("=" * 64)

    print(
        "DATA_ROLE:",
        data_role
    )

    print(
        "HEADER:",
        "YES" if header_seen else "NO"
    )

    print(
        "TELEMETRY ROWS:",
        telemetry_rows
    )

    print(
        "COMPLETE:",
        "YES" if complete_seen else "NO"
    )

    print("=" * 64)

    if not header_seen:

        print()
        print(
            "RECORDER ERROR:"
        )

        print(
            "Expected CSV header was never received."
        )

        print(
            EXPECTED_HEADER
        )

        print(
            "No file was saved."
        )

        sys.exit(1)

    if telemetry_rows == 0:

        print()
        print(
            "RECORDER ERROR:"
        )

        print(
            "No telemetry rows were received."
        )

        print(
            "No file was saved."
        )

        sys.exit(1)

    if not complete_seen:

        print()
        print(
            "RECORDER ERROR:"
        )

        print(
            "Experiment completion marker was not received."
        )

        print(
            "No file was saved."
        )

        sys.exit(1)

    if data_role not in (
        "TRAINING",
        "INDEPENDENT_TEST"
    ):

        print()
        print(
            "RECORDER ERROR:"
        )

        print(
            "Unknown or missing DATA_ROLE."
        )

        print(
            "No file was saved."
        )

        sys.exit(1)

    # ========================================================
    # Determine destination
    # ========================================================

    output_directory, prefix = (
        get_output_configuration(
            data_role
        )
    )

    os.makedirs(
        output_directory,
        exist_ok=True
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    filename = "{}_{}.csv".format(
        prefix,
        timestamp
    )

    output_path = unique_path(
        os.path.join(
            output_directory,
            filename
        )
    )

    # ========================================================
    # Save dataset
    # ========================================================

    try:

        with open(
            output_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            for line in lines:

                file.write(
                    line + "\n"
                )

    except Exception as exc:

        print()
        print(
            "RECORDER ERROR:"
        )

        print(
            "Could not save dataset."
        )

        print(exc)

        sys.exit(1)

    # ========================================================
    # Final confirmation
    # ========================================================

    print()
    print("=" * 64)
    print("DATASET SAVED SUCCESSFULLY")
    print("=" * 64)

    print(
        output_path
    )

    print()

    print(
        "DATA_ROLE:",
        data_role
    )

    print(
        "Telemetry rows:",
        telemetry_rows
    )

    print("=" * 64)

    return output_path


# ============================================================
# Main
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "ECHO-X serial telemetry recorder"
        )
    )

    parser.add_argument(
        "--port",
        default=None,
        help=(
            "Explicit serial port, "
            "for example COM9"
        )
    )

    args = parser.parse_args()

    port_name = select_port(
        args.port
    )

    record(
        port_name
    )


if __name__ == "__main__":

    main()