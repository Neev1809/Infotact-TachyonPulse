"""Compute an aggregate over a batch of events."""
import os

from aiohttp import web


async def health(request):
    return web.json_response({"pid": os.getpid()})


def score():
    return sum((n * 17) % 101 for n in range(1_000_000))


async def work(request):
    return web.json_response({"score": score(), "pid": os.getpid()})


app = web.Application()
app.add_routes([web.get("/health", health), web.get("/work", work)])

if __name__ == "__main__":
    web.run_app(app, host="127.0.0.1", port=8202, access_log=None)
