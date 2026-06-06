#!/usr/bin/env python3
"""
D-Logg serial reader for Home Assistant addon.
This script reads sensor values from the serial interface and publishes them to MQTT.
Run this file as dlogg2mqtt.py.
"""

import json
import logging
import os
import signal
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import serial
import paho.mqtt.client as mqtt

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

OPTIONS_PATH = Path("/data/options.json")


def load_options():
    if not OPTIONS_PATH.is_file():
        return {}

    try:
        return json.loads(OPTIONS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning("Unable to read options file %s: %s", OPTIONS_PATH, exc)
        return {}


OPTIONS = load_options()


def get_option(name, default=None):
    if name in OPTIONS:
        return OPTIONS[name]

    env_name = name.upper()
    if env_name in os.environ:
        return os.environ[env_name]
    if name in os.environ:
        return os.environ[name]

    return default


def parse_int(value, default):
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return default


def parse_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


MQTT_HOST = get_option("mqtt_host", "core-mosquitto")
MQTT_PORT = parse_int(get_option("mqtt_port", 1883), 1883)
MQTT_USER = get_option("mqtt_user", "")
MQTT_PASSWORD = get_option("mqtt_password", "")
MQTT_TOPIC = get_option("mqtt_topic", "dlogg/state")
MQTT_RETAIN = parse_bool(get_option("mqtt_retain", True), True)
MQTT_DISCOVERY_PREFIX = get_option("mqtt_discovery_prefix", "homeassistant")
MQTT_DEVICE_ID = get_option("mqtt_device_id", "dlogg_serial_reader")
MQTT_DEVICE_NAME = get_option("mqtt_device_name", "Dlogg-App")

SERIAL_PORT = get_option(
    "serial_port",
    "/dev/serial/by-id/usb-FTDI_FT232R_USB_UART-if00-port0",
)
SERIAL_BAUDRATE = parse_int(get_option("serial_baudrate", 115200), 115200)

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


def connect_mqtt():
    logger.info("Connecting MQTT to %s:%s", MQTT_HOST, MQTT_PORT)
    client = mqtt.Client(protocol=mqtt.MQTTv311)
    if MQTT_USER or MQTT_PASSWORD:
        client.username_pw_set(MQTT_USER, MQTT_PASSWORD)

    connected_event = threading.Event()

    def on_connect(client_, userdata, flags, rc):
        if rc == 0:
            logger.info("MQTT connection established")
            connected_event.set()
        else:
            logger.error("MQTT connect failed with rc=%s", rc)

    client.on_connect = on_connect
    client.loop_start()

    while running:
        try:
            client.connect(MQTT_HOST, MQTT_PORT)
            break
        except Exception as exc:
            logger.error("MQTT connect failed: %s", exc)
            time.sleep(10)

    if not connected_event.wait(timeout=30):
        raise RuntimeError("MQTT connection timed out")

    return client


def publish_values(client, values):
    payload = json.dumps(values)
    info = client.publish(MQTT_TOPIC, payload, retain=MQTT_RETAIN)
    info.wait_for_publish(timeout=10)
    if info.rc != mqtt.MQTT_ERR_SUCCESS:
        raise RuntimeError(f"MQTT publish failed with rc={info.rc}")
    logger.info("Published values to %s: %s", MQTT_TOPIC, payload)


def publish_discovery(client):
    device = {
        "identifiers": [MQTT_DEVICE_ID],
        "manufacturer": "Technische Alternative",
        "model": "D-LOGG",
        "name": MQTT_DEVICE_NAME,
    }

    sensors = [
        {
            "key": "temperature_1",
            "name": "Buffer Top",
            "device_class": "temperature",
            "unit": "°C",
            "template": "{{ value_json.temperature_1 }}",
        },
        {
            "key": "temperature_2",
            "name": "Buffer Middle",
            "device_class": "temperature",
            "unit": "°C",
            "template": "{{ value_json.temperature_2 }}",
        },
        {
            "key": "temperature_3",
            "name": "Buffer Bottom",
            "device_class": "temperature",
            "unit": "°C",
            "template": "{{ value_json.temperature_3 }}",
        },
        {
            "key": "temperature_4",
            "name": "from Collector",
            "device_class": "temperature",
            "unit": "°C",
            "template": "{{ value_json.temperature_4 }}",
        },
        {
            "key": "temperature_5",
            "name": "to Collector",
            "device_class": "temperature",
            "unit": "°C",
            "template": "{{ value_json.temperature_5 }}",
        },
        {
            "key": "flow_rate",
            "name": "Collector Flow Rate",
            "device_class": None,
            "unit": "L/min",
            "template": "{{ value_json.flow_rate }}",
        },
        {
            "key": "power",
            "name": "Solar Thermal Power",
            "device_class": "power",
            "unit": "kW",
            "template": "{{ value_json.power }}",
        },
    ]

    for sensor in sensors:
        discovery_topic = (
            f"{MQTT_DISCOVERY_PREFIX}/sensor/{MQTT_DEVICE_ID}_{sensor['key']}/config"
        )
        payload = {
            "name": sensor["name"],
            "state_topic": MQTT_TOPIC,
            "value_template": sensor["template"],
            "unit_of_measurement": sensor["unit"],
            "unique_id": f"{MQTT_DEVICE_ID}_{sensor['key']}",
            "device": device,
        }
        if sensor["device_class"]:
            payload["device_class"] = sensor["device_class"]

        discovery_payload = json.dumps(payload)
        info = client.publish(discovery_topic, discovery_payload, retain=True)
        info.wait_for_publish(timeout=10)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT discovery publish failed for {discovery_topic} rc={info.rc}")
        logger.info("Published MQTT discovery config to %s: %s", discovery_topic, discovery_payload)


def main():
    logger.info("Dlogg-App addon starting")
    logger.info("Serial port: %s", SERIAL_PORT)
    logger.info("Serial baudrate: %s", SERIAL_BAUDRATE)
    logger.info("MQTT host: %s", MQTT_HOST)
    logger.info("MQTT port: %s", MQTT_PORT)
    logger.info("MQTT topic: %s", MQTT_TOPIC)
    logger.info("MQTT discovery prefix: %s", MQTT_DISCOVERY_PREFIX)
    logger.info("MQTT device id: %s", MQTT_DEVICE_ID)

    mqtt_client = connect_mqtt()
    publish_discovery(mqtt_client)

    while running:
        try:
            values = read_dlogg()
            publish_values(mqtt_client, values)
        except Exception as exc:
            logger.error("Error reading/publishing D-Logg data: %s", exc)
        time.sleep(60)

    logger.info("D-Logg addon stopped")


if __name__ == '__main__':
    main()
