FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/home/sentinel

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --system sentinel && \
    useradd --system --gid sentinel \
    --create-home \
    --home-dir /home/sentinel sentinel

COPY --chown=sentinel:sentinel stable/app.py /app/app.py

USER sentinel

EXPOSE 8001

HEALTHCHECK --interval=5s --timeout=3s \
    --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=2)" || exit 1

CMD ["gunicorn", "--workers", "1", \
     "--bind", "0.0.0.0:8001", \
     "--access-logfile", "-", \
     "--error-logfile", "-", "app:app"]
