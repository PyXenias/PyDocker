FROM python:3.9-slim

# System-Abhängigkeiten installieren
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Docker CLI installieren
RUN curl -fsSL https://get.docker.com | sh

# Arbeitsverzeichnis setzen
WORKDIR /app

# Python-Abhängigkeiten installieren
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Anwendung kopieren
COPY . .

# Port exponieren
EXPOSE 5000

# Anwendung starten
CMD ["python", "app.py", "--host", "0.0.0.0", "--port", "5000"]
