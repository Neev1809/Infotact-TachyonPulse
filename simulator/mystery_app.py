"""Standalone FastAPI review workload."""

import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

if __package__:
    from .mystery_helpers import collect_items
else:
    from mystery_helpers import collect_items


@asynccontextmanager
async def lifespan(app):
    print(f"Target app PID: {os.getpid()}", flush=True)
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/fast-a")
async def first():
    return {"section": "a"}


@app.get("/fast-b")
async def second():
    return {"section": "b"}


@app.get("/fast-c")
async def third():
    return {"section": "c"}


def assemble_summary():
    return {"items": collect_items()}


@app.get("/report")
async def report():
    return assemble_summary()


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001, workers=1)
