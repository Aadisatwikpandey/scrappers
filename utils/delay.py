import asyncio
import random

from config.settings import (
    DETAIL_DELAY_MAX,
    DETAIL_DELAY_MIN,
    PAGE_DELAY_MAX,
    PAGE_DELAY_MIN,
)


async def page_delay():
    delay = random.uniform(PAGE_DELAY_MIN, PAGE_DELAY_MAX)
    await asyncio.sleep(delay)


async def detail_delay():
    delay = random.uniform(DETAIL_DELAY_MIN, DETAIL_DELAY_MAX)
    await asyncio.sleep(delay)
