
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY sql ./sql
COPY data ./data

RUN mkdir -p reports

EXPOSE 8000

CMD ["uvicorn", "src.p2_api:app", "--host", "0.0.0.0", "--port", "8000"]
