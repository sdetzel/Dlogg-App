# Hello World Addon

A basic Home Assistant addon that demonstrates the minimal setup required to create an addon.

## What this addon does

- Starts a Python application
- Logs "Hello World" to the Home Assistant logs
- Keeps running to maintain the addon state

## Installation

1. Add this folder to your Home Assistant addons repository
2. Go to Settings → Add-ons → Create addon repository
3. Add the repository URL containing this addon
4. Install the addon
5. Start the addon

## Logs

Once running, you can view the addon logs in the Home Assistant frontend:
- Settings → Add-ons & Integrations → Add-ons → Hello World Addon → Logs

## Files

- `config.yaml` - Addon configuration
- `Dockerfile` - Container build instructions
- `app.py` - Python application
- `README.md` - This file

## Building locally

To test the addon locally:

```bash
docker build -t hello-world-addon --build-arg BUILD_FROM=alpine:latest .
docker run hello-world-addon
```
