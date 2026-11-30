FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SAX_ENV=production

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system --uid 10001 --create-home appuser

COPY sax_practice/ ./sax_practice/
COPY migrations/ ./migrations/
COPY run.py ./

USER appuser
EXPOSE 5052

CMD ["sh", "-c", "flask --app run.py db upgrade && exec gunicorn --bind 0.0.0.0:${PORT:-5052} run:app"]
