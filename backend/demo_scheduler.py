import asyncio
import logging

from backend.demo_cleanup import cleanup_expired_workspaces

logger = logging.getLogger(__name__)

CLEANUP_INTERVAL = 300


async def run_cleanup_scheduler():

    while True:

        try:
            removed = await asyncio.to_thread(
                cleanup_expired_workspaces
            )

            if removed:
                logger.info(
                    "Removed %s expired demo workspaces.",
                    removed
                )

        except Exception:
            logger.exception("Demo cleanup failed.")

        await asyncio.sleep(CLEANUP_INTERVAL)
