from fastapi import WebSocket, WebSocketDisconnect
from .live import Monitor
from fastapi import Request, HTTPException
from starlette.concurrency import run_in_threadpool
from .claims import parse
from .media import analyse, MAX_SIZE
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.middleware("http")
async def local_headers(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; media-src 'self' blob:; connect-src 'self' ws://127.0.0.1:* ws://localhost:*"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/health")
def health():
    return {"status": "ready"}


@app.get("/capabilities")
def capabilities():
    """What runs locally and what each optional online lookup would send."""
    from .caller import model_name
    from .llm import status
    from .speakers import available
    from .voice import available as voice_ready

    return {
        "local": {
            "Transcription": f"Whisper {model_name()} · on this computer",
            "Speaker separation": "pyannote segmentation + WeSpeaker · on this computer" if available() else "Not installed",
            "Local AI": (
                f"{status()['model']} via Ollama · on this computer"
                if status()["installed"]
                else "Ollama or model not available · rules only"
            ),
            "Synthetic voice": "Pellav2 ONNX · on this computer" if voice_ready() else "Not installed",
            "Sound labels": "YAMNet + PANNs · on this computer",
        },
        "online": {
            "Public records": "GB grid: date and hour. Open-Meteo: date, hour and rounded coordinates. Nominatim: one place name.",
            "Transport": "FlyItalyADSB and Realtime Trains: time window and rounded point or station code.",
            "Flight snapshots": "adsb.lol: rounded latitude/longitude and radius, during a recording only.",
            "Cloud AI": "Transcript text, typed claims and structured clues. Never audio.",
        },
    }


def local(request):
    return request.headers.get("origin") in (None, "http://" + request.headers["host"])


async def read_media(request: Request):
    if not local(request):
        raise HTTPException(403, "Use the local page.")
    from tempfile import TemporaryFile

    data = TemporaryFile()
    if int(request.headers.get("content-length", 0)) > MAX_SIZE:
        raise HTTPException(413, "Choose a file up to 1 GiB.")
    async for part in request.stream():
        if data.tell() + len(part) > MAX_SIZE:
            raise HTTPException(413, "Choose a file up to 1 GiB.")
        data.write(part)
    if int(request.headers.get("content-length", data.tell())) != data.tell():
        data.close()
        raise HTTPException(413, "Incomplete upload.")
    data.seek(0)
    return data


@app.post("/listen/{mode}")
async def preview(mode: str, request: Request):
    from fastapi import Response
    from .audio_view import listen
    from .media import decode

    if mode not in ("tonal", "transient"):
        raise HTTPException(422, "Unknown listening mode")
    raw = await read_media(request)
    try:
        samples, _ = await run_in_threadpool(decode, raw)
        if len(samples) > 16000 * 30:
            raise ValueError("Select up to 30 seconds")
        return Response(
            await run_in_threadpool(listen, samples, mode), media_type="audio/wav"
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    finally:
        raw.close()


@app.post("/stream")
async def stream(request: Request):
    from .stream import messages
    from fastapi.responses import StreamingResponse

    try:
        claims = parse(request.headers.get("x-claims", "{}"))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    file = await read_media(request)
    return StreamingResponse(
        messages(
            file,
            claims,
            request.headers.get("x-public") == "yes",
            request.headers.get("x-ai") == "yes",
            request.headers.get("x-local-ai", "yes") == "yes",
            request.headers.get("x-offline") == "strict",
        ),
        media_type="application/x-ndjson",
    )


@app.post("/analyse")
async def upload(request: Request):
    data = await read_media(request)
    try:
        return await run_in_threadpool(
            analyse,
            data,
            parse(request.headers.get("x-claims", "{}")),
            request.headers.get("x-public") == "yes",
            request.headers.get("x-ai") == "yes",
            request.headers.get("x-viewer") == "full",
            local_ai=request.headers.get("x-local-ai", "yes") == "yes",
            offline=request.headers.get("x-offline") == "strict",
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    finally:
        data.close()


@app.get("/sounds/classes")
def sound_classes():
    from .sounds import classes

    return classes()


@app.post("/sounds/search")
async def sound_search(request: Request):
    if not local(request):
        raise HTTPException(403, "Use the local page.")
    try:
        body = await request.json()
        digest, query = str(body["sha256"]), str(body["query"]).strip()
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(422, "Send sha256 and query.") from exc
    if not query or len(query) > 120:
        raise HTTPException(422, "Type a short description of a sound.")
    from . import clap

    hits = await run_in_threadpool(clap.search, digest, query)
    if hits is None:
        raise HTTPException(404, "Analyse the file again to search it.")
    return {"query": query, "hits": hits}


@app.post("/flights/snapshot")
async def flight_snapshot(request: Request):
    """Opt-in live flight context. Sends a ~1 km rounded point to adsb.lol."""
    import httpx

    from .flights import snapshot

    if not local(request) or request.headers.get("x-consent") != "adsb":
        raise HTTPException(403, "Flight snapshots need explicit consent.")
    try:
        body = await request.json()
        return await run_in_threadpool(snapshot, body["lat"], body["lon"], body.get("radius", 10))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
        raise HTTPException(422, "Check the public area and radius.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(502, "adsb.lol unavailable.") from exc


@app.post("/rescore")
async def rescore(request: Request):
    """Re-run the scam rules on a user-corrected transcript. Text only, rules only."""
    if not local(request):
        raise HTTPException(403, "Use the local page.")
    body = await request.body()
    if len(body) > 512_000:
        raise HTTPException(413, "Transcript too long.")
    try:
        import json

        rows = json.loads(body)["transcript"][:2000]
        transcript = [
            {
                "start": float(r["start"]),
                "end": float(r["end"]),
                "text": str(r["text"])[:2000],
                "speaker": (str(r["speaker"])[:40] if r.get("speaker") else None),
            }
            for r in rows
        ]
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(422, "Send a transcript list.") from exc
    from .scam import assess

    return assess(transcript)


@app.get("/")
def home():
    from fastapi.responses import FileResponse

    return FileResponse("app/static/index.html")


@app.websocket("/live")
async def live(socket: WebSocket):
    import asyncio
    import time
    from concurrent.futures import ThreadPoolExecutor

    if not local(socket):
        return await socket.close(1008)
    await socket.accept()
    monitor = Monitor()
    lock = asyncio.Lock()
    heavy = ThreadPoolExecutor(1)
    scores = ThreadPoolExecutor(1)
    voice_jobs = set()
    loop = asyncio.get_running_loop()
    jobs = set()

    async def send(message):
        async with lock:
            await socket.send_json(message)

    async def voice_result(samples, start, received, transcript):
        try:
            message = await loop.run_in_executor(scores, monitor.score, samples, start, received, transcript)
            await send(message)
        except (RuntimeError, WebSocketDisconnect):
            pass

    async def speech(samples, start, received, partial=False):
        try:
            result = await loop.run_in_executor(heavy, monitor.slow, samples, start, received, partial)
            await send(result)
            if result.get("transcript"):
                if len(voice_jobs) >= 3:
                    await send({"type":"notice","text":"Voice window skipped · detector busy","start":start})
                else:
                    task = asyncio.create_task(voice_result(samples, start, received, result["transcript"]))
                    voice_jobs.add(task)
                    task.add_done_callback(voice_jobs.discard)
        except (RuntimeError, WebSocketDisconnect):
            pass

    try:
        while True:
            message = await socket.receive()
            if message["type"] == "websocket.disconnect":
                break
            if message.get("text") and not monitor.elapsed:
                try:
                    monitor.claims = parse(message["text"])
                except ValueError:
                    return await socket.close(1008)
                continue
            packet = message.get("bytes", b"")
            if len(packet) != 32000:
                return await socket.close(1003)
            received = time.monotonic()
            tick, ready = await run_in_threadpool(monitor.process, packet)
            tick["delay"] = round(time.monotonic() - received, 2)
            tick["backlog"] = len(jobs)
            await send(tick)
            if ready is not None and not (len(ready) == 3 and jobs):
                # Heavy models never block capture: they queue behind one worker.
                # Partial checks are skipped while the worker is busy.
                job = asyncio.create_task(speech(*ready[:2], received, len(ready) == 3))
                jobs.add(job)
                job.add_done_callback(jobs.discard)
    except WebSocketDisconnect:
        pass
    finally:
        for task in jobs | voice_jobs:
            task.cancel()
        heavy.shutdown(wait=False, cancel_futures=True)
        scores.shutdown(wait=False, cancel_futures=True)


@app.get("/demo.wav")
def demo():
    from .demo import generate
    from fastapi import Response

    return Response(generate(), media_type="audio/wav")
