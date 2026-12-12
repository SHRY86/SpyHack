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


def local(request):
    return request.headers.get("origin") in (None, "http://" + request.headers["host"])


@app.post("/analyse")
async def upload(request: Request):
    if not local(request):
        raise HTTPException(403, "Use the local page.")
    data = bytearray()
    if int(request.headers.get("content-length", 0)) > MAX_SIZE:
        raise HTTPException(413, "Choose a file under 64 MiB.")
    async for part in request.stream():
        if len(data) + len(part) > MAX_SIZE:
            raise HTTPException(413, "Choose a file under 64 MiB.")
        data.extend(part)
    try:
        return await run_in_threadpool(
            analyse,
            data,
            parse(request.headers.get("x-claims", "{}")),
            request.headers.get("x-public") == "yes",
            request.headers.get("x-ai") == "yes",
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/")
def home():
    from fastapi.responses import FileResponse

    return FileResponse("app/static/index.html")


@app.websocket("/live")
async def live(socket: WebSocket):
    if not local(socket):
        return await socket.close(1008)
    await socket.accept()
    monitor = Monitor()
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
            await socket.send_json(await run_in_threadpool(monitor.process, packet))
    except WebSocketDisconnect:
        pass


@app.get("/demo.wav")
def demo():
    from .demo import generate
    from fastapi import Response

    return Response(generate(), media_type="audio/wav")
