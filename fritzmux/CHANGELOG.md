# Changelog

## 0.2.0

- Behoben: Streams brachen bei Playern mit mehreren Verbindungen (z. B. WebOS-IPTV-Player) nach wenigen Sekunden ab
- Ein ffmpeg-Prozess pro Kanal; die Daten werden an jeden Client kopiert statt aufgeteilt
- ffmpeg stoppt erst nach `stream_timeout` Sekunden ohne Client (Option wirkt jetzt tatsächlich)
- HEAD-Anfragen auf `/stream/{id}` werden beantwortet, ohne ffmpeg zu starten
- Behoben: 500-Fehler „read() called while another coroutine is already waiting“
- ffmpeg-Banner nicht mehr im Log
- Upstream-Stand fest auf Commit `e8be8d4` gepinnt

## 0.1.0

- Erste Version des Home-Assistant-Add-ons für FritzMux
- Persistente Daten unter `/data` (inkl. Backup durch Home Assistant)
- Einstellbar: maximale Streams, Stream-Timeout, EPG-Intervall
