"""Order pricing with multiple processes."""
import os

from fastapi import FastAPI

app = FastAPI()


@app.get("/health")
async def health():
    return {"pid": os.getpid()}


@app.get("/work")
async def quote():
    return {"pid": os.getpid(), "price": sum(i % 97 for i in range(500_000))}
