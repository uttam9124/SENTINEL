
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOME=/home/sentinel

RUN groupadd --system sentinel && \
    useradd --system \
    --create-home \
    --home-dir /home/sentinel \
    --gid sentinel sentinel

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY recovery_engine.py .

RUN mkdir -p /app/logs && \
    chown -R sentinel:sentinel /app /home/sentinel

USER sentinel

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s \
    --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=3)" || exit 1

CMD ["gunicorn", \
     "--workers", "1", \
     "--bind", "0.0.0.0:8080", \
     "--timeout", "60", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "recovery_engine:app"]
