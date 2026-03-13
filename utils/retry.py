import asyncio
import functools

from config.settings import MAX_RETRIES, RETRY_BASE_DELAY
from utils.logger import get_logger

log = get_logger("retry")


def with_retry(func):
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        last_exc = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                last_exc = e
                delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
                log.warning(
                    "Attempt %d/%d failed for %s: %s. Retrying in %ds...",
                    attempt,
                    MAX_RETRIES,
                    func.__name__,
                    e,
                    delay,
                )
                await asyncio.sleep(delay)
        log.error("All %d attempts failed for %s", MAX_RETRIES, func.__name__)
        raise last_exc

    return wrapper
