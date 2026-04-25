import asyncio
import json
import logging
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from .config import (
    API_KEY,
    CORS_ORIGINS,
    OUTPUT_DIR,
    PROJECT_ROOT,
    RATE_LIMIT_ENABLED,
    RATE_LIMIT_MAX_REQUESTS,
    RATE_LIMIT_WINDOW_SECONDS,
    REDIS_URL,
    SERVE_STATIC,
    USE_MEMORY_STORE,
)
from .redis_job import get_job, job_key
from .routers.export import router as export_router
from .routers.generate import router as generate_router
from .routers.upload import router as upload_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_origins = [o.strip() for o in CORS_ORIGINS if o.strip()]
if not _origins:
    _origins = ["*"]

app = FastAPI(title="SynthFace API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(generate_router)
app.include_router(export_router)

_rate_state: dict[tuple[str, str], list[float]] = {}


def _client_ip(req: Request) -> str:
    xff = req.headers.get("x-forwarded-for", "").strip()
    if xff:
        return xff.split(",")[0].strip() or "unknown"
    c = req.client
    return c.host if c else "unknown"


@app.middleware("http")
async def auth_and_rate_limit(request: Request, call_next):
    path = request.url.path
    # Keep health and static UI frictionless.
    if path in ("/api/health", "/", "/synthface.html"):
        return await call_next(request)

    if API_KEY and request.headers.get("x-api-key", "").strip() != API_KEY:
        return JSONResponse(status_code=401, content={"detail": "unauthorized"})

    if RATE_LIMIT_ENABLED:
        now = time.time()
        key = (_client_ip(request), path)
        hits = _rate_state.setdefault(key, [])
        cutoff = now - RATE_LIMIT_WINDOW_SECONDS
        hits[:] = [t for t in hits if t >= cutoff]
        if len(hits) >= RATE_LIMIT_MAX_REQUESTS:
            return JSONResponse(status_code=429, content={"detail": "rate limit exceeded"})
        hits.append(now)

    return await call_next(request)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/result/{job_id}")
def download_result(job_id: str):
    j = get_job(job_id)
    if not j:
        raise HTTPException(404, detail="unknown job")
    if j.get("status") != "completed":
        raise HTTPException(400, detail="job not completed")
    p = j.get("result_path", "")
    path = Path(p) if p else None
    if path and path.is_file():
        return FileResponse(path, media_type="video/mp4", filename="synthface_output.mp4")
    fallback = OUTPUT_DIR / f"{job_id}_out.mp4"
    if fallback.is_file():
        return FileResponse(fallback, media_type="video/mp4", filename="synthface_output.mp4")
    raise HTTPException(404, detail="result file missing")


@app.websocket("/ws/{job_id}")
async def websocket_job(ws: WebSocket, job_id: str):
    if API_KEY and ws.query_params.get("api_key", "").strip() != API_KEY:
        await ws.close(code=4401)
        return
    await ws.accept()

    async def send_snapshot() -> None:
        snap = get_job(job_id)
        if snap:
            await ws.send_text(
                json.dumps(
                    {
                        "stage": snap.get("stage", ""),
                        "progress": int(snap.get("progress", 0) or 0),
                        "status": snap.get("status", ""),
                        "error": snap.get("error") or None,
                    }
                )
            )

    try:
        await send_snapshot()

        if USE_MEMORY_STORE:
            last = ""
            while True:
                snap = get_job(job_id)
                sig = json.dumps(
                    {
                        "stage": snap.get("stage", ""),
                        "progress": snap.get("progress", "0"),
                        "status": snap.get("status", ""),
                    }
                )
                if sig != last:
                    last = sig
                    await send_snapshot()
                st = snap.get("status", "")
                if st in ("completed", "failed"):
                    await asyncio.sleep(0.3)
                    break
                await asyncio.sleep(0.25)
            return

        import redis.asyncio as aioredis

        r = aioredis.from_url(REDIS_URL, decode_responses=True)
        pubsub = r.pubsub()
        channel = f"{job_key(job_id)}:events"
        await pubsub.subscribe(channel)

        try:
            while True:
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=30.0)
                if msg and msg.get("type") == "message" and msg.get("data"):
                    await ws.send_text(msg["data"])
                else:
                    await asyncio.sleep(0.05)
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
            await r.close()

    except WebSocketDisconnect:
        logger.info("ws disconnect %s", job_id)


# Static UI — same origin as API (set window.SYNTHFACE_API = location.origin or rely on default in page)
if SERVE_STATIC:
    _ui = PROJECT_ROOT / "synthface.html"

    @app.get("/")
    def serve_index():
        if not _ui.is_file():
            raise HTTPException(404, detail="synthface.html not found")
        return FileResponse(_ui, media_type="text/html")

    @app.get("/synthface.html")
    def serve_ui_named():
        return serve_index()
