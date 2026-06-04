#!/usr/bin/env python3
"""
D-Logg serial reader for Home Assistant addon.
This script reads sensor values from the serial interface and logs them.
"""

import json
import logging
import os
import signal
import sys
import time
from datetime import datetime

import serial

SERIAL_PORT = os.getenv("SERIAL_PORT") or os.getenv(
    "serial_port",
    "/dev/serial/by-id/usb-FTDI_FT232R_USB_UART-if00-port0",
)
SERIAL_BAUDRATE = int(
    os.getenv("SERIAL_BAUDRATE") or os.getenv("serial_baudrate", "115200")
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

running = True

def handle_shutdown(signum, frame):
    global running
    logger.info("Shutdown signal received (%s)", signum)
    running = False

signal.signal(signal.SIGINT, handle_shutdown)
signal.signal(signal.SIGTERM, handle_shutdown)


def read_exact(ser, size):
    data = ser.read(size)
    if len(data) != size:
        raise RuntimeError(f"Expected {size} bytes but got {len(data)}")
    return data


def connect_serial():
    logger.info("Opening serial port %s at %s baud", SERIAL_PORT, SERIAL_BAUDRATE)
    return serial.Serial(SERIAL_PORT, SERIAL_BAUDRATE, timeout=1)


def read_dlogg():
    with connect_serial() as ser:
        send_data = bytes.fromhex("20 10 18 00 00 00 00 48")
        receive_check = bytes.fromhex("21 43 a8 1d c5")

        ser.write(send_data)
        if read_exact(ser, 5) != receive_check:
            raise RuntimeError("Step 1 failed")

        ser.write(bytes.fromhex("21 43"))
        if read_exact(ser, 1) != bytes.fromhex("80"):
            raise RuntimeError("Step 2 failed")

        ser.write(bytes.fromhex("81"))
        if read_exact(ser, 1) != bytes.fromhex("a8"):
            raise RuntimeError("Step 3 failed")

        ser.write(bytes.fromhex("ab"))
        response = read_exact(ser, 30)

        temps = []
        for i in range(5):
            start = 1 + i * 2
            raw = int.from_bytes(response[start:start + 2], "little")
            temps.append((raw - 8192) / 10.0)

        flow_raw = int.from_bytes(response[11:13], "little")
        flow_rate = (flow_raw & 0x0FFF) * 4

        power_raw = int.from_bytes(response[23:25], "little")
        power = power_raw / 10.0

        return {
            "temperature_1": round(temps[0], 1),
            "temperature_2": round(temps[1], 1),
            "temperature_3": round(temps[2], 1),
            "temperature_4": round(temps[3], 1),
            "temperature_5": round(temps[4], 1),
            "flow_rate": flow_rate,
            "power": round(power, 1),
            "last_update": datetime.now().isoformat(),
        }


def main():
    logger.info("D-Logg addon starting")
    logger.info("Serial port: %s", SERIAL_PORT)
    logger.info("Serial baudrate: %s", SERIAL_BAUDRATE)

    while running:
        try:
            values = read_dlogg()
            logger.info("Read values: %s", json.dumps(values))
        except Exception as exc:
            logger.error("Serial read failed: %s", exc)
        time.sleep(60)

    logger.info("D-Logg addon stopped")


if __name__ == '__main__':
    main()

##REMOVE THIS COMMENT