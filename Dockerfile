FROM python:3.12-slim

# Fzueli 11.1.1: build directly from the reviewed, tracked application source.

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/fzueli
COPY app/ /srv/fzueli/app/
COPY scripts/apply-source-patches.py /tmp/apply-source-patches.py

RUN python /tmp/apply-source-patches.py /srv/fzueli/app \
    && pip install --no-cache-dir -r /srv/fzueli/app/requirements.txt \
    && rm -f /tmp/apply-source-patches.py

WORKDIR /srv/fzueli/app
EXPOSE 10000
CMD ["sh", "-c", "exec uvicorn server:app --host 0.0.0.0 --port ${PORT:-10000}"]
