"""Run one local worker with a known scoring workload."""
import os

import uvicorn
from fastapi import FastAPI

app = FastAPI()


def compute_score():
    score = 0
    for i in range(240000):
        score += i % 17
    return score


def render_page():
    return "".join(f"<li>Item {i}</li>" for i in range(20000))


@app.get("/work")
async def work():
    return {"score": compute_score()}


@app.get("/render")
async def render():
    return render_page()


@app.get("/ok")
async def ok():
    return {"ok": True}


if __name__ == "__main__":
    print(f"PID {os.getpid()}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8002, workers=1, access_log=False)
