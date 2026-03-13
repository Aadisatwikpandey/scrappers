import random

from playwright.async_api import async_playwright

from browser.stealth import apply_stealth
from config.platform_config import USER_AGENTS
from config.settings import HEADLESS
from utils.logger import get_logger

log = get_logger("browser")


class BrowserManager:
    def __init__(self):
        self._playwright = None
        self._browser = None

    async def start(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=HEADLESS,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )
        log.info("Browser launched (headless=%s)", HEADLESS)

    async def new_context(self):
        ua = random.choice(USER_AGENTS)
        context = await self._browser.new_context(
            user_agent=ua,
            locale="en-IN",
            timezone_id="Asia/Kolkata",
            viewport={"width": 1366, "height": 768},
            geolocation={"latitude": 19.076, "longitude": 72.8777},
            permissions=["geolocation"],
        )
        log.info("New context created with UA: %s...", ua[:50])
        return context

    async def new_page(self, context=None):
        if context is None:
            context = await self.new_context()
        page = await context.new_page()
        await apply_stealth(page)
        return page, context

    async def close(self):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        log.info("Browser closed")
