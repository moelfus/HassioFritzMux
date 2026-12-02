FROM python:3.12-slim

# Upstream-Version: Branch, Tag oder Commit-SHA von
# https://github.com/ElectronicResearch/fritzmux
# Für reproduzierbare Builds hier einen festen Commit eintragen.
ARG FRITZMUX_REF=main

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

EXPOSE 8181

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8181"]
