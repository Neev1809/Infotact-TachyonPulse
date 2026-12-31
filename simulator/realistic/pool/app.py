"""Fetch an estimate without occupying the event loop."""
import asyncio
import os
import time
from threading import get_ident

from fastapi import FastAPI

app = FastAPI()


def lookup():
    time.sleep(0.1)
    return {"price": 42, "worker": get_ident()}


@app.get("/health")
async def health():
    return {"pid": os.getpid()}


@app.get("/work")
async def work():
    return await asyncio.get_running_loop().run_in_executor(None, lookup)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8205, access_log=False)
