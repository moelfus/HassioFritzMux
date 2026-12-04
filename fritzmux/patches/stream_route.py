import asyncio  # wird auch von api_stream_test benötigt


@router.get("/stream/{channel_id}")
async def stream_channel(channel_id: str):
    ch = m3u_handler.CHANNELS.get(channel_id)
    if not ch:
        return Response(status_code=404, content="Channel not found")

    try:
        subscription = await stream_manager.subscribe(ch.rtsp_url, channel_id)
    except stream_manager.TunersBusy:
        return Response(status_code=503, content="All tuners busy")
    except stream_manager.StreamFailed as exc:
        logger.warning("Stream for %s failed: %s", channel_id, exc)
        return Response(status_code=502, content=f"Stream failed: {exc}")

    async def gen():
        try:
            async for chunk in subscription.chunks():
                yield chunk
        finally:
            subscription.close()

    return StreamingResponse(
        gen(),
        media_type="video/MP2T",
        headers={"Cache-Control": "no-cache"},
    )


@router.head("/stream/{channel_id}")
async def stream_channel_head(channel_id: str):
    # Manche Player prüfen den Stream vorab per HEAD; dafür kein ffmpeg starten.
    if channel_id not in m3u_handler.CHANNELS:
        return Response(status_code=404)

    async def _empty():
        return
        yield  # pragma: no cover

    return StreamingResponse(_empty(), media_type="video/MP2T", headers={"Cache-Control": "no-cache"})


