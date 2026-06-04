#!/usr/bin/env python3
"""
Hello World Addon for Home Assistant
Logs a message to stdout which appears in the Home Assistant logs
"""

import json
import logging
import os
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

import serial
import paho.mqtt.client as mqtt

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)

logger = logging.getLogger(__name__)

def main():
    """Main function to log Hello World"""
    logger.info("Hello World from Home Assistant Addon!")
    logger.info(f"Started at {datetime.now().isoformat()}")
    
    # Keep the addon running
    while True:
        try:
            pass
        except KeyboardInterrupt:
            logger.info("Addon stopped by user")
            break

if __name__ == '__main__':
    main()
