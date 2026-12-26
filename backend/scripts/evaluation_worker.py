import asyncio
import logging

from app.evaluation.service import worker

if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(worker())
