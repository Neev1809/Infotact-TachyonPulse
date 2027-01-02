"""Short local example for CPython run mode. No sockets or external attachment."""
import asyncio

from simulator.mystery_app import report
from simulator.target_app import block


async def example():
    for _ in range(8):
        await asyncio.create_task(block(), name="demo-block")
        await asyncio.sleep(.02)
        await asyncio.create_task(report(), name="demo-report")
        await asyncio.sleep(.02)


if __name__ == "__main__":
    asyncio.run(example())
