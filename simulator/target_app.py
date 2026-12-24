"""Deliberately unhealthy FastAPI target for TachyonPulse profiling experiments."""

import asyncio
import json
import os
import threading
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

# Deliberately retained between requests for the leak demonstration.
LEAKED_BUFFERS: list[bytes] = []
LARGE_JSON_PAYLOAD = ""


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Prepare a repeatable workload and identify the profiled process."""
    global LARGE_JSON_PAYLOAD
    LARGE_JSON_PAYLOAD = json.dumps([{"item": number} for number in range(200_000)])
    print(f"Target app PID: {os.getpid()}", flush=True)
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/ok")
async def ok() -> dict[str, str]:
    """Return a healthy baseline response."""
    return {"status": "ok"}


@app.get("/block")
async def block() -> dict[str, str]:
    # Intentional event-loop blocker: synchronous sleep pauses every async task.
    time.sleep(0.05)  # noqa: ASYNC251 - deliberate event-loop freeze for profiling
    return {"status": "blocked"}


@app.get("/slow-json")
async def slow_json() -> dict[str, int]:
    # Intentional event-loop blocker: synchronous JSON parsing runs inside this route.
    parsed_payload = json.loads(LARGE_JSON_PAYLOAD)
    return {"items": len(parsed_payload)}


@app.get("/cpu")
async def cpu() -> dict[str, int]:
    # Intentional CPU spike: this pure-Python loop monopolizes the event loop.
    total = sum(number * number for number in range(2_000_000))
    return {"total": total}


@app.get("/leak")
async def leak() -> dict[str, int]:
    # Intentional memory leak: each request retains an additional 10 KB buffer.
    LEAKED_BUFFERS.append(b"x" * 10_240)
    return {"leaked_buffers": len(LEAKED_BUFFERS)}


def busy_thread(seconds: float, completion: threading.Event) -> None:
    """Consume CPU briefly in a standard OS thread."""
    deadline = time.perf_counter() + seconds
    while time.perf_counter() < deadline:
        sum(number * number for number in range(2_000))
    completion.set()


@app.get("/thread-work")
async def thread_work() -> dict[str, str]:
    # Intentional mixed stacks: a normal thread runs while the coroutine polls it.
    completion = threading.Event()
    worker = threading.Thread(target=busy_thread, args=(0.05, completion))
    worker.start()
    while not completion.is_set():
        await asyncio.sleep(0.001)
    worker.join()
    return {"status": "thread work complete"}


@app.get("/health")
async def health() -> dict[str, str]:
    """Provide the health endpoint used by the future snapshot feature."""
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
