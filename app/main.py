from contextlib import asynccontextmanager
import threading

from fastapi import FastAPI

from app.config import settings
from app.poller import run_loop

_poller_thread: threading.Thread | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Start the Gmail poller in a background thread when RUN_POLLER is enabled."""
    global _poller_thread
    stop_event = threading.Event()
    if settings.run_poller:
        _poller_thread = threading.Thread(
            target=run_loop,
            args=(stop_event,),
            daemon=True,
            name="gmail-poller",
        )
        _poller_thread.start()
    try:
        yield
    finally:
        stop_event.set()
        if _poller_thread is not None and _poller_thread.is_alive():
            _poller_thread.join(timeout=5)
        _poller_thread = None


app = FastAPI(title="AI customer support", lifespan=lifespan)


@app.get("/")
def root() -> dict:
    return {"service": "ai-customer-support", "status": "ok"}


@app.get("/health")
def health() -> dict:
    poller_status = (
        "running"
        if _poller_thread is not None and _poller_thread.is_alive()
        else ("stopped" if settings.run_poller else "disabled")
    )
    return {"status": "ok", "poller": poller_status}