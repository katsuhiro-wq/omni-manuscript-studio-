# Build OmniManuscript Studio (OMS) for Google Cloud Run
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PORT=8080 \
    DISABLE_AUTH=true

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code and default data
COPY . .

EXPOSE 8080

# Run with Gunicorn production WSGI server
CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 0 "app.main:create_app()"
