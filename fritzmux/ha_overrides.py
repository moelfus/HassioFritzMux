

# --- Home Assistant Add-on: Optionen aus /data/options.json übernehmen ---
import json as _ha_json
from pathlib import Path as _HaPath

try:
    _ha_opts = _ha_json.loads(_HaPath("/data/options.json").read_text(encoding="utf-8"))
except Exception:
    _ha_opts = {}

MAX_STREAMS = int(_ha_opts.get("max_streams", MAX_STREAMS))
STREAM_TIMEOUT = int(_ha_opts.get("stream_timeout", STREAM_TIMEOUT))
EPG_FETCH_INTERVAL = int(_ha_opts.get("epg_fetch_interval", EPG_FETCH_INTERVAL))
