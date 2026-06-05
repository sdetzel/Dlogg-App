ARG BUILD_FROM=alpine:latest
FROM ${BUILD_FROM}

# Install Python 3, pip, and required Python packages
RUN apk add --no-cache python3 py3-pip
RUN python3 -m venv /app/venv && /app/venv/bin/pip install --no-cache-dir pyserial paho-mqtt

# Set working directory
WORKDIR /app

# Copy the Python script
COPY dlogg2mqtt.py .

# Run the script inside the virtual environment
CMD ["/app/venv/bin/python", "dlogg2mqtt.py"]
