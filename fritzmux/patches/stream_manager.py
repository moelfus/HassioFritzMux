"""FritzMux stream manager (Ersatz durch das Home-Assistant-Add-on).

Pro Kanal läuft genau ein ffmpeg-Prozess. Seine Ausgabe wird an jeden
verbundenen Client *kopiert* (Broadcast) statt zwischen ihnen aufgeteilt.
ffmpeg wird erst STREAM_TIMEOUT Sekunden nach dem Gehen des letzten Clients
beendet, damit kurze Reconnects und Probe-Verbindungen (z. B. von
Smart-TV-Playern) den Stream nicht abreißen lassen.
"""
import asyncio
import collections
import logging
import signal
from typing import Optional

from app.config import DEFAULT_FFMPEG_PATH, MAX_STREAMS, STREAM_TIMEOUT

logger = logging.getLogger(__name__)

CHUNK_SIZE = 65536          # Lesegröße von ffmpeg stdout
CLIENT_QUEUE_CHUNKS = 64    # Puffer je Client (~4 MB); bei Überlauf fallen alte Daten weg
BACKLOG_CHUNKS = 16         # ~1 MB, den neue Clients sofort bekommen (schnellerer Start)
FIRST_DATA_TIMEOUT = 10.0   # Sekunden bis ffmpeg erste Daten liefern muss
MAX_LOGGED_LINES = 30       # ffmpeg-Meldungen je Prozess als WARNING, danach DEBUG

_BANNER_PREFIXES = ("ffmpeg version", "built with", "configuration:", "lib")


class TunersBusy(Exception):
    pass


class StreamFailed(Exception):
    pass


def _force_put(queue: asyncio.Queue, item) -> None:
    """Element einreihen; ist die Queue voll, das älteste verwerfen."""
    if queue.full():
        try:
            queue.get_nowait()
        except asyncio.QueueEmpty:
            pass
    queue.put_nowait(item)


class _Channel:
    def __init__(self, channel_id: str, rtsp_url: str):
        self.channel_id = channel_id
        self.rtsp_url = rtsp_url
        self.process: Optional[asyncio.subprocess.Process] = None
        self.clients: set[asyncio.Queue] = set()
        self.backlog: collections.deque = collections.deque(maxlen=BACKLOG_CHUNKS)
        self.first_data = asyncio.Event()
        self.finished = asyncio.Event()
        self.stderr_tail: collections.deque = collections.deque(maxlen=10)
        self.idle_handle: Optional[asyncio.TimerHandle] = None
        self._tasks: list[asyncio.Task] = []

    @property
    def alive(self) -> bool:
        return (
            self.process is not None
            and self.process.returncode is None
            and not self.finished.is_set()
        )

    async def start(self) -> None:
        logger.info("Starting ffmpeg for channel %s: %s", self.channel_id, self.rtsp_url)
        self.process = await asyncio.create_subprocess_exec(
            DEFAULT_FFMPEG_PATH,
            "-hide_banner",
            "-rtsp_transport", "udp",
            "-timeout", "5000000",
            "-i", self.rtsp_url,
            "-c", "copy",
            "-f", "mpegts",
            "-",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            preexec_fn=lambda: signal.signal(signal.SIGPIPE, signal.SIG_DFL),
        )
        self._tasks = [
            asyncio.create_task(self._pump_stdout()),
            asyncio.create_task(self._pump_stderr()),
        ]

    async def _pump_stdout(self) -> None:
        assert self.process is not None and self.process.stdout is not None
        try:
            while True:
                chunk = await self.process.stdout.read(CHUNK_SIZE)
                if not chunk:
                    break
                self.backlog.append(chunk)
                self.first_data.set()
                for queue in list(self.clients):
                    _force_put(queue, chunk)
        except Exception:
            logger.exception("Stream error for channel %s", self.channel_id)
        finally:
            self.finished.set()
            for queue in list(self.clients):
                _force_put(queue, None)  # Ende signalisieren
            await _forget(self)
            await self._terminate()

    async def _pump_stderr(self) -> None:
        assert self.process is not None and self.process.stderr is not None
        logged = 0
        while True:
            line = await self.process.stderr.readline()
            if not line:
                return
            text = line.decode("utf-8", errors="replace").strip()
            if not text or text.startswith(_BANNER_PREFIXES):
                continue
            self.stderr_tail.append(text)
            if logged < MAX_LOGGED_LINES:
                logger.warning("ffmpeg[%s]: %s", self.channel_id, text)
                logged += 1
            else:
                logger.debug("ffmpeg[%s]: %s", self.channel_id, text)

    async def _terminate(self) -> None:
        process = self.process
        if process is None or process.returncode is not None:
            return
        process.terminate()
        try:
            await asyncio.wait_for(process.wait(), timeout=5)
        except asyncio.TimeoutError:
            process.kill()
            try:
                await process.wait()
            except ProcessLookupError:
                pass

    async def stop(self) -> None:
        if self.idle_handle is not None:
            self.idle_handle.cancel()
            self.idle_handle = None
        if self.alive:
            logger.info("Stopping ffmpeg for channel %s", self.channel_id)
        await self._terminate()


_channels: dict[str, _Channel] = {}
_lock = asyncio.Lock()


async def _forget(channel: _Channel) -> None:
    async with _lock:
        if _channels.get(channel.channel_id) is channel:
            del _channels[channel.channel_id]


async def _stop_if_idle(channel: _Channel) -> None:
    async with _lock:
        channel.idle_handle = None
        if channel.clients:
            return
        if _channels.get(channel.channel_id) is channel:
            del _channels[channel.channel_id]
    logger.info("No clients for %ss on channel %s", STREAM_TIMEOUT, channel.channel_id)
    await channel.stop()


class Subscription:
    """Ein verbundener Client eines Kanals."""

    def __init__(self, channel: _Channel, queue: asyncio.Queue):
        self.channel = channel
        self.queue = queue
        self._closed = False

    async def chunks(self):
        while True:
            chunk = await self.queue.get()
            if chunk is None:
                return
            yield chunk

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        channel = self.channel
        channel.clients.discard(self.queue)
        logger.info("Client left channel %s (%d remaining)", channel.channel_id, len(channel.clients))
        if not channel.clients and channel.alive and channel.idle_handle is None:
            loop = asyncio.get_running_loop()
            channel.idle_handle = loop.call_later(
                STREAM_TIMEOUT, lambda: asyncio.create_task(_stop_if_idle(channel))
            )


async def subscribe(rtsp_url: str, channel_id: str) -> Subscription:
    """Client an einen Kanal hängen; startet ffmpeg bei Bedarf.

    Wirft TunersBusy, wenn MAX_STREAMS erreicht ist, und StreamFailed,
    wenn ffmpeg keine Daten liefert.
    """
    async with _lock:
        channel = _channels.get(channel_id)
        if channel is not None and not channel.alive:
            del _channels[channel_id]
            channel = None
        if channel is None:
            if len(_channels) >= MAX_STREAMS:
                logger.warning("Max streams (%d) reached, rejecting %s", MAX_STREAMS, channel_id)
                raise TunersBusy()
            channel = _Channel(channel_id, rtsp_url)
            _channels[channel_id] = channel
            try:
                await channel.start()
            except Exception as exc:
                del _channels[channel_id]
                raise StreamFailed(f"ffmpeg konnte nicht gestartet werden: {exc}") from exc
        if channel.idle_handle is not None:
            channel.idle_handle.cancel()
            channel.idle_handle = None
        queue: asyncio.Queue = asyncio.Queue(maxsize=CLIENT_QUEUE_CHUNKS)
        for chunk in channel.backlog:
            queue.put_nowait(chunk)
        channel.clients.add(queue)
        logger.info("Client joined channel %s (%d connected)", channel_id, len(channel.clients))

    subscription = Subscription(channel, queue)
    if not channel.first_data.is_set():
        loop = asyncio.get_running_loop()
        deadline = loop.time() + FIRST_DATA_TIMEOUT
        while not channel.first_data.is_set():
            if channel.finished.is_set() or loop.time() >= deadline:
                subscription.close()
                if channel.finished.is_set():
                    detail = " | ".join(channel.stderr_tail) or "ffmpeg beendet ohne Daten"
                else:
                    detail = f"ffmpeg lieferte nach {FIRST_DATA_TIMEOUT:.0f}s keine Daten"
                    if not channel.clients:
                        await _stop_if_idle(channel)
                raise StreamFailed(detail[:300])
            await asyncio.sleep(0.1)
    return subscription


# --- Kompatibilität mit dem restlichen Upstream-Code ---

def active_stream_count() -> int:
    return sum(1 for c in _channels.values() if c.alive)


async def stop_ffmpeg(channel_id: str) -> None:
    async with _lock:
        channel = _channels.pop(channel_id, None)
    if channel is not None:
        await channel.stop()


async def cleanup_stale() -> None:
    async with _lock:
        for cid in [cid for cid, c in _channels.items() if not c.alive]:
            del _channels[cid]
