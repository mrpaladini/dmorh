# Imagem unica da demo de RH: interface web + API + agente + banco SQLite.
FROM debian:trixie-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH \
    DB_PATH=/data/ferias.db

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/venv \
    && mkdir /data && chown 1000:1000 /data

WORKDIR /srv
COPY app/requirements.txt .
RUN pip install --no-cache-dir --retries 10 --resume-retries 10 -r requirements.txt

COPY app/ .

# O PCAI roda os pods sem root
USER 1000
EXPOSE 8000

# Gera o banco so se ele ainda nao existir ou for de uma versao anterior dos dados.
CMD ["sh", "-c", "python seed_ferias.py --se-preciso && exec uvicorn api:app --host 0.0.0.0 --port 8000"]
