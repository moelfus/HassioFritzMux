FROM python:3.12-slim

# Upstream-Version: Branch, Tag oder Commit-SHA von
# https://github.com/ElectronicResearch/fritzmux
# Fest gepinnt, weil die Stream-Patches (patches/) auf diesen Stand abgestimmt sind.
ARG FRITZMUX_REF=e8be8d4645086d338bc559e1b17bc95bc60de989

ENV DEBIAN_FRONTEND=noninteractive \
    PIP_ROOT_USER_ACTION=ignore \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ADD https://github.com/ElectronicResearch/fritzmux/archive/${FRITZMUX_REF}.tar.gz /tmp/fritzmux.tar.gz

RUN tar -xzf /tmp/fritzmux.tar.gz --strip-components=1 -C /app \
    && rm /tmp/fritzmux.tar.gz \
    && pip install --no-cache-dir -r requirements.txt \
    # Persistente Daten liegen bei Home Assistant unter /data
    && rm -rf /app/data \
    && ln -s /data /app/data

# Add-on-Optionen (/data/options.json) an die Upstream-Konfiguration anhängen
COPY ha_overrides.py /tmp/ha_overrides.py
RUN cat /tmp/ha_overrides.py >> /app/app/config.py && rm /tmp/ha_overrides.py

# Stream-Korrektur: ein ffmpeg pro Kanal, Daten an alle Clients kopieren,
# Stopp erst nach stream_timeout ohne Clients (behebt Abbrüche bei Smart-TV-Playern)
COPY patches /tmp/patches
RUN python /tmp/patches/apply.py && rm -rf /tmp/patches

EXPOSE 8181

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8181"]
