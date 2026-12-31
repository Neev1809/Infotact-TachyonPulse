"""Product inventory service."""
import asyncio
import json
import os
from contextlib import asynccontextmanager

import aiosqlite
from fastapi import FastAPI, Response


async def refresh(db):
    while True:
        await db.execute("UPDATE products SET stock = (stock + 1) % 100")
        await db.commit()
        await asyncio.sleep(2)


@asynccontextmanager
async def lifespan(app):
    async with aiosqlite.connect(":memory:") as db:
        await db.execute("CREATE TABLE products (sku INTEGER, stock INTEGER)")
        await db.executemany("INSERT INTO products VALUES (?,?)", [(i, i % 100) for i in range(500)])
        app.state.db = db
        worker = asyncio.create_task(refresh(db))
        try:
            yield
        finally:
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)


app = FastAPI(lifespan=lifespan)


@app.get("/health")
async def health():
    return {"pid": os.getpid()}


@app.get("/work")
async def inventory():
    async with app.state.db.execute("SELECT sku, stock FROM products") as cursor:
        products = [{"sku": k, "stock": q} for k, q in await cursor.fetchall()]
    export = json.dumps({"inventory": products * 200})
    return Response(export, media_type="application/json")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8201, access_log=False)
