FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_APP=run.py
EXPOSE 5000

CMD ["sh", "-c", "flask db upgrade && flask seed && gunicorn --worker-class gthread --threads 100 -w 1 --bind 0.0.0.0:${PORT:-5000} wsgi:app"]
