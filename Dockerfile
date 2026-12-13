FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/fzueli
COPY Fzueli-source-10.0.0-novo.zip /tmp/Fzueli-source.zip
COPY scripts/apply-source-patches.py /tmp/apply-source-patches.py

RUN mkdir -p /srv/fzueli/app \
    && python -c "import zipfile; zipfile.ZipFile('/tmp/Fzueli-source.zip').extractall('/srv/fzueli/app')" \
    && python /tmp/apply-source-patches.py /srv/fzueli/app \
    && pip install --no-cache-dir -r /srv/fzueli/app/requirements.txt \
    && rm -f /tmp/Fzueli-source.zip /tmp/apply-source-patches.py

WORKDIR /srv/fzueli/app
EXPOSE 10000
CMD ["sh", "-c", "exec uvicorn server:app --host 0.0.0.0 --port ${PORT:-10000}"]
