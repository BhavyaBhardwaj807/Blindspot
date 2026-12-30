"""Cooperatively stoppable local services. Paid jobs are never dispatched."""

import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path


async def main():
    stop = Path(os.environ["BLINDSPOT_STOP_FILE"])

    def stopped():
        return stop.exists()

    service = sys.argv[1]
    heartbeat = Path(f"{stop}.{service}.heartbeat")

    async def pulse():
        try:
            while not stopped():
                heartbeat.touch()
                await asyncio.sleep(2)
        finally:
            heartbeat.unlink(missing_ok=True)

    async def run_worker(worker):
        watcher = asyncio.create_task(pulse())
        try:
            await worker(
                local_safe=True,
                local_since=datetime.fromisoformat(os.environ["BLINDSPOT_LOCAL_SINCE"]),
                stop_requested=stopped,
            )
        finally:
            watcher.cancel()
            await asyncio.gather(watcher, return_exceptions=True)

    if service == "api":
        import uvicorn

        server = uvicorn.Server(
            uvicorn.Config(
                "app.main:app",
                host="127.0.0.1",
                port=int(os.environ["BLINDSPOT_API_PORT"]),
                access_log=False,
            )
        )

        async def monitor():
            while not stopped():
                await asyncio.sleep(0.25)
            server.should_exit = True

        watcher = asyncio.create_task(monitor())
        try:
            await server.serve()
        finally:
            watcher.cancel()
    elif service == "arena":
        from app.arena.worker import worker

        await run_worker(worker)
    elif service == "evaluation":
        from app.evaluation.service import worker

        await run_worker(worker)
    else:
        raise SystemExit("Unknown service")


if __name__ == "__main__":
    asyncio.run(main())
