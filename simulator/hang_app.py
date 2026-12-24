"""Local watchdog exercise. Run with python simulator/hang_app.py."""
import asyncio
import os
import threading
import time
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app):
    print(f"Hang demo PID: {os.getpid()}", flush=True)
    yield


app = FastAPI(lifespan=lifespan)
gate = threading.Lock()
gate.acquire()
worker = None


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/ok")
async def ok():
    return {"status": "ok"}


@app.get("/freeze")
async def freeze():
    # Intentional hang of the only event loop, including /health.
    time.sleep(25)  # noqa: ASYNC251 - deliberate event-loop freeze for profiling
    return {"status": "recovered"}


def wait_forever():
    gate.acquire()


@app.get("/thread-stuck")
async def thread_stuck():
    # Only the daemon worker hangs. Health stays responsive, so no watchdog incident.
    global worker
    if worker is None:
        worker = threading.Thread(target=wait_forever, daemon=True, name="stuck-worker")
        worker.start()
    await asyncio.to_thread(worker.join, 0.25)
    return {"stuck": worker.is_alive()}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8003)
