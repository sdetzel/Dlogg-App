# Dlogg-App

A Home Assistant addon that reads D-Logg sensor data over serial and publishes it to MQTT.

## What this addon does

- Starts a Python application
- Reads D-Logg values from a serial adapter
- Publishes JSON sensor data to MQTT
- Publishes Home Assistant MQTT discovery configurations
- Keeps running to maintain the addon state

## Installation

1. Add this folder to your Home Assistant addons repository
2. Go to Settings → Add-ons → Create addon repository
3. Add the repository URL containing this addon
4. Install the addon
5. Start the addon

## Logs

Once running, you can view the addon logs in the Home Assistant frontend:
- Settings → Add-ons & Integrations → Add-ons → Dlogg-App → Logs

## Files

- `config.yaml` - Addon configuration
- `Dockerfile` - Container build instructions
- `dlogg2mqtt.py` - Python application
- `README.md` - This file

## Building locally

To test the addon locally:

```bash
docker build -t dlogg-app --build-arg BUILD_FROM=alpine:latest .
docker run dlogg-app
```
