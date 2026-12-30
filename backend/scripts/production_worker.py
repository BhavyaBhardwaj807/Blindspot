"""Production worker process entry point. Frozen demo workers never claim jobs."""

import argparse
import asyncio
import signal

from app.core.release import validate_release


async def main(kind):
    validate_release()
    # The release is read-only. Keep the service available without claiming old queues.
    stopped = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stopped.set)
    print(kind + " worker paused for the frozen production demo", flush=True)
    await stopped.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["arena", "evaluation"])
    asyncio.run(main(parser.parse_args().kind))
