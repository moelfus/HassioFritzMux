"""Spielt die Stream-Korrekturen beim Docker-Build in den FritzMux-Code ein.

Bricht den Build mit einer klaren Meldung ab, wenn sich der Upstream-Code so
geändert hat, dass der Patch nicht mehr passt.
"""
import shutil
import sys
from pathlib import Path

APP = Path("/app/app")
HERE = Path(__file__).parent

START = '@router.get("/stream/{channel_id}")'
END = '@router.post("/api/stream/test")'


def fail(msg: str) -> None:
    print(f"FritzMux-Patch fehlgeschlagen: {msg}", file=sys.stderr)
    sys.exit(1)


shutil.copyfile(HERE / "stream_manager.py", APP / "stream_manager.py")

routes_path = APP / "web" / "routes.py"
routes = routes_path.read_text(encoding="utf-8")
if routes.count(START) != 1 or routes.count(END) != 1:
    fail("Stream-Route in app/web/routes.py nicht eindeutig gefunden – Upstream hat sich geändert.")
start = routes.index(START)
end = routes.index(END)
if end < start:
    fail("Unerwartete Reihenfolge der Routen in app/web/routes.py.")

replacement = (HERE / "stream_route.py").read_text(encoding="utf-8")
routes_path.write_text(routes[:start] + replacement + routes[end:], encoding="utf-8")
print("FritzMux-Patch angewendet: Stream-Broadcast und HEAD-Route.")
