# FritzMux

RTSP → HTTP IPTV-Relay für das DVB-C-Fernsehen der AVM Fritzbox.

## Einrichtung

1. Add-on starten und **Web-UI öffnen** (`http://<HA-IP>:8181/`).
2. **Fritzbox-Scan** ausführen oder die M3U-Playlist der Fritzbox importieren.
3. Optional EPG-Quellen hinzufügen und den Sendern zuordnen.
4. Im IPTV-Player eintragen:
   - Playlist: `http://<HA-IP>:8181/api/channels.m3u`
   - EPG: `http://<HA-IP>:8181/api/epg.xml`

## Optionen

- **max_streams** (Standard `4`): maximale Zahl gleichzeitiger Streams. Die Fritzbox hat meist 4 DVB-C-Tuner.
- **stream_timeout** (Standard `15`): Sekunden ohne Client, bis ein Stream beendet wird.
- **epg_fetch_interval** (Standard `3600`): Sekunden zwischen automatischen EPG-Abrufen.

Nach Änderungen das Add-on neu starten.

## Hinweise

- Das Add-on nutzt das Host-Netzwerk; Port 8181 muss frei sein.
- Alle Daten (Sender, EPG, Logos) liegen in `/data` und sind in Home-Assistant-Backups enthalten.
- Es gibt keinen Ingress-Zugang über die Seitenleiste; das Web-UI läuft direkt auf Port 8181.
