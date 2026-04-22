FROM python:3.11-slim

# Install system dependencies if needed (e.g., for faster crypto)
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create directories for downloads and sessions
RUN mkdir -p /downloads /sessions

VOLUME ["/downloads", "/sessions"]

CMD ["python", "main.py"]
