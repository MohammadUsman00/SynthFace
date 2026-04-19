import json
import threading
from typing import Any, Optional

from .config import REDIS_URL, USE_MEMORY_STORE

if not USE_MEMORY_STORE:
    import redis

_MEM_LOCK = threading.Lock()
_MEM_JOBS: dict[str, dict[str, str]] = {}
_MEMORY_EVENT_SEQ: dict[str, int] = {}


def _client():
    if USE_MEMORY_STORE:
        return None
    return redis.from_url(REDIS_URL, decode_responses=True)


def job_key(job_id: str) -> str:
    return f"synthface:job:{job_id}"


def _publish(job_id: str, stage: str, progress: int, status: str, error: str = "") -> None:
    payload = json.dumps({"stage": stage, "progress": progress, "status": status, "error": error or None})
    if USE_MEMORY_STORE:
        with _MEM_LOCK:
            _MEMORY_EVENT_SEQ[job_id] = _MEMORY_EVENT_SEQ.get(job_id, 0) + 1
            # store last event for optional consumers
            d = _MEM_JOBS.setdefault(job_id, {})
            d["_last_event"] = payload
        return
    r = _client()
    ch = f"{job_key(job_id)}:events"
    r.publish(ch, payload)


def set_job(
    job_id: str,
    *,
    status: Optional[str] = None,
    stage: Optional[str] = None,
    progress: Optional[int] = None,
    message: Optional[str] = None,
    error: Optional[str] = None,
    photo_path: Optional[str] = None,
    audio_path: Optional[str] = None,
    result_path: Optional[str] = None,
    extra: Optional[dict[str, Any]] = None,
) -> None:
    mapping: dict[str, str] = {}
    if status is not None:
        mapping["status"] = status
    if stage is not None:
        mapping["stage"] = stage
    if progress is not None:
        mapping["progress"] = str(progress)
    if message is not None:
        mapping["message"] = message
    if error is not None:
        mapping["error"] = error
    if photo_path is not None:
        mapping["photo_path"] = photo_path
    if audio_path is not None:
        mapping["audio_path"] = audio_path
    if result_path is not None:
        mapping["result_path"] = result_path
    if extra is not None:
        mapping["extra"] = json.dumps(extra)

    if USE_MEMORY_STORE:
        with _MEM_LOCK:
            d = _MEM_JOBS.setdefault(job_id, {})
            d.update(mapping)
    else:
        r = _client()
        key = job_key(job_id)
        if mapping:
            r.hset(key, mapping=mapping)
            r.expire(key, 86400 * 2)

    st = status
    prog = progress
    sg = stage
    err = error
    if st is None or prog is None or sg is None:
        h = get_job(job_id)
        st = st or h.get("status", "")
        prog = int(h.get("progress", "0") or 0) if prog is None else prog
        sg = sg or h.get("stage", "")
        err = err if error is not None else h.get("error", "")
    if st is not None and prog is not None and sg is not None:
        _publish(job_id, sg, int(prog), st, err or "")


def get_job(job_id: str) -> dict[str, str]:
    if USE_MEMORY_STORE:
        with _MEM_LOCK:
            return dict(_MEM_JOBS.get(job_id, {}))
    r = _client()
    h = r.hgetall(job_key(job_id))
    return dict(h)


def update_progress(job_id: str, stage: str, progress: int, status: str = "running") -> None:
    set_job(job_id, status=status, stage=stage, progress=progress)
