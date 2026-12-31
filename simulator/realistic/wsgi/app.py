"""Threaded delivery estimate service."""
import os
import time

from flask import Flask
from waitress import serve

app = Flask(__name__)


@app.get("/health")
def health():
    return {"pid": os.getpid()}


@app.get("/work")
def delivery():
    time.sleep(0.15)
    return {"days": 3, "pid": os.getpid()}


if __name__ == "__main__":
    serve(app, host="127.0.0.1", port=8203, threads=4)
