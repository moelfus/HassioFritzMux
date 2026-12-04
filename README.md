# FritzMux – Home Assistant Add-on

Home-Assistant-Add-on für [FritzMux](https://github.com/ElectronicResearch/fritzmux), ein RTSP → HTTP IPTV-Relay für das DVB-C-Fernsehen der AVM Fritzbox.

Die Fritzbox liefert ihre TV-Playlist mit `rtsp://`-Adressen, die viele moderne IPTV-Player nicht abspielen können. FritzMux importiert die Playlist, stellt die Sender als HTTP-Streams bereit und liefert zusätzlich EPG-Daten (XMLTV) und Senderlogos.

Dieses Repository enthält nur die Add-on-Hülle. Der FritzMux-Quellcode wird beim Installieren direkt aus dem Upstream-Repository geladen.

## Funktionen

- RTSP → HTTP-Relay per ffmpeg (Stream-Copy, kein Transcoding, geringe CPU-Last)
- Bis zu 4 parallele Streams (einstellbar); Streams starten bei Bedarf und stoppen ohne Clients
- Fritzbox-Scanner und M3U-Import (URL, Datei-Upload oder Scan)
- EPG-Proxy mit mehreren XMLTV-Quellen (auch `.xml.gz`), automatische Aktualisierung
- Logo-Proxy und -Cache
- Senderverwaltung im Web-UI (bearbeiten, gruppieren, filtern, EPG zuordnen)

## Installation

1. In Home Assistant **Einstellungen → Add-ons → Add-on-Store** öffnen.
2. Oben rechts **⋮ → Repositories** wählen und diese URL hinzufügen:
   ```
   https://github.com/moelfus/HassioFritzMux
   ```
3. Den Store neu laden, **FritzMux** auswählen und **Installieren** klicken.
   Das Image wird lokal gebaut; auf einem Raspberry Pi kann das beim ersten Mal einige Minuten dauern.
4. Das Add-on starten und über **Web-UI öffnen** aufrufen (`http://<HA-IP>:8181/`).

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fmoelfus%2FHassioFritzMux)

### Alternative: lokales Add-on

Den Ordner `fritzmux/` nach `/addons/fritzmux/` auf den Home-Assistant-Host kopieren (z. B. über das Samba- oder SSH-Add-on). Danach im Add-on-Store **⋮ → Nach Updates suchen** wählen; das Add-on erscheint unter **Lokale Add-ons**.

## Erste Schritte

1. Im Web-UI den **Fritzbox-Scan** starten oder die M3U-Playlist der Fritzbox importieren.
2. Optional EPG-Quellen hinzufügen und den Sendern zuordnen.
3. Im IPTV-Player (z. B. VLC, Kodi, TiviMate, Jellyfin) eintragen:

| Zweck    | URL                                    |
|----------|----------------------------------------|
| Playlist | `http://<HA-IP>:8181/api/channels.m3u` |
| EPG      | `http://<HA-IP>:8181/api/epg.xml`      |

## Konfiguration

| Option               | Standard | Beschreibung                                            |
|----------------------|----------|---------------------------------------------------------|
| `max_streams`        | `4`      | Maximale Zahl gleichzeitiger Streams (1–8). Die Fritzbox hat meist 4 DVB-C-Tuner. |
| `stream_timeout`     | `15`     | Sekunden ohne Client, bis ein Stream beendet wird.      |
| `epg_fetch_interval` | `3600`   | Sekunden zwischen automatischen EPG-Abrufen.            |

Nach einer Änderung das Add-on neu starten.

## Technische Hinweise

- **Netzwerk:** Das Add-on läuft im Host-Netzwerk (`host_network: true`), damit RTSP/RTP von der Fritzbox ohne Port-Weiterleitungen funktioniert. Port **8181** muss auf dem Host frei sein.
- **Daten:** Sender, EPG-Quellen, EPG-Cache und Logos liegen im persistenten Add-on-Verzeichnis `/data` und werden von Home-Assistant-Backups erfasst.
- **Kein Ingress:** Das Web-UI wird direkt über Port 8181 aufgerufen, nicht über die Seitenleiste. Die IPTV-Player brauchen diesen Port ohnehin.
- **Architekturen:** `amd64`, `aarch64`, `armv7`.

## Aufbau des Repositories

```
.
├── repository.yaml          # Metadaten für den Add-on-Store
├── README.md
└── fritzmux/
    ├── config.yaml          # Add-on-Definition (Optionen, Netzwerk, Architekturen)
    ├── Dockerfile           # Lädt FritzMux aus dem Upstream-Repo und installiert ffmpeg
    ├── ha_overrides.py      # Übernimmt die Add-on-Optionen in die FritzMux-Konfiguration
    ├── patches/             # Korrekturen am Upstream-Code (Stream-Broadcast), beim Build eingespielt
    ├── DOCS.md              # Dokumentation im Add-on-Tab „Dokumentation“
    ├── CHANGELOG.md
    └── translations/        # Beschriftungen der Optionen (de/en)
```

## Änderungen gegenüber Upstream

Das Add-on ersetzt beim Build die Stream-Verwaltung von FritzMux (`patches/`):

- **Ein ffmpeg pro Kanal, Daten an alle Clients kopiert.** Upstream teilt die ffmpeg-Ausgabe zwischen mehreren Verbindungen auf und beendet ffmpeg, sobald *eine* Verbindung endet. Player, die zwei Verbindungen öffnen (z. B. der IPTV-Player unter WebOS), brachen dadurch nach 2–3 Sekunden ab.
- **Verzögerter Stopp:** ffmpeg läuft nach dem letzten Client noch `stream_timeout` Sekunden weiter; kurze Reconnects starten den Tuner nicht neu.
- **HEAD-Anfragen** auf `/stream/{id}` werden beantwortet, ohne einen Tuner zu belegen.

`patches/apply.py` bricht den Build mit einer klaren Meldung ab, wenn der Upstream-Code nicht mehr zum Patch passt.

## Updates

Im `Dockerfile` legt `ARG FRITZMUX_REF` fest, welcher Upstream-Commit gebaut wird. Er ist fest gepinnt, weil die Patches darauf abgestimmt sind. Vor einem Wechsel prüfen, ob `app/stream_manager.py` und die Stream-Route in `app/web/routes.py` upstream geändert wurden.

So bringst du eine neue Version auf Home Assistant:

1. `FRITZMUX_REF` anpassen und Patches prüfen.
2. `version` in `fritzmux/config.yaml` erhöhen und `CHANGELOG.md` ergänzen.
3. Committen und pushen. Home Assistant bietet danach ein Update an und baut das Image neu.

## Credits und Lizenz

FritzMux stammt von [ElectronicResearch](https://github.com/ElectronicResearch/fritzmux). Dieses Repository enthält nur die Home-Assistant-Paketierung. Das Upstream-Projekt nennt derzeit keine Lizenz; bitte vor einer Weitergabe mit dem Autor klären.
