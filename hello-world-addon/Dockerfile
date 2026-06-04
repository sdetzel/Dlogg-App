ARG BUILD_FROM=alpine:latest
FROM ${BUILD_FROM}

# Install Python 3 and pip
RUN apk add --no-cache python3 py3-pip

# Set working directory
WORKDIR /app

# Copy the Python script
COPY app.py .

# Run the script
CMD ["python3", "app.py"]
