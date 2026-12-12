from fastapi import Request, HTTPException
from starlette.concurrency import run_in_threadpool
from .claims import parse
from .media import analyse, MAX_SIZE
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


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
            analyse, data, parse(request.headers.get("x-claims", "{}"))
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/")
def home():
    from fastapi.responses import FileResponse

    return FileResponse("app/static/index.html")
