FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (Playwright needs some)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers
RUN playwright install chromium
RUN playwright install-deps chromium

COPY . .

# Create prometheus dir
RUN mkdir -p /tmp/prometheus_multiproc

ENV PYTHONPATH=/app
