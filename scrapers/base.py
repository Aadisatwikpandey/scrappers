import abc
from dataclasses import dataclass, field

from browser.manager import BrowserManager
from config.platform_config import PLATFORM_CONFIGS
from config.settings import MAX_PAGES_PER_SEARCH, MAX_RESULTS_PER_PLATFORM
from utils.delay import detail_delay, page_delay
from utils.logger import get_logger
from utils.retry import with_retry


@dataclass
class RawBusiness:
    name: str = ""
    phone: str = ""
    email: str = ""
    address: str = ""
    city: str = ""
    category: str = ""
    has_website: bool = False
    source_platform: str = ""


class BaseScraper(abc.ABC):
    platform_name: str = ""

    def __init__(self, browser_manager: BrowserManager):
        self.browser = browser_manager
        self.config = PLATFORM_CONFIGS[self.platform_name]
        self.selectors = self.config["selectors"]
        self.log = get_logger(f"scraper.{self.platform_name}")

    def build_url(self, city: str, category: str) -> str:
        template = self.config["url_template"]
        slug = category.lower().replace(" ", "-")
        query = category.replace(" ", "+")
        return template.format(city=city, category=slug, query=query, slug=slug)

    @with_retry
    async def scrape(self, city: str, category: str) -> list[RawBusiness]:
        self.log.info("Scraping %s in %s on %s", category, city, self.platform_name)
        results = []
        page, context = await self.browser.new_page()
        try:
            url = self.build_url(city, category)
            self.log.info("Navigating to %s", url)
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page_delay()

            results = await self._extract_listings(page, city, category)
            self.log.info(
                "Extracted %d raw listings from %s", len(results), self.platform_name
            )
        except Exception as e:
            self.log.error("Error scraping %s/%s: %s", city, category, e)
            raise
        finally:
            await context.close()
        return results

    @abc.abstractmethod
    async def _extract_listings(
        self, page, city: str, category: str
    ) -> list[RawBusiness]:
        pass

    async def _paginate_and_collect(
        self, page, city: str, category: str
    ) -> list[RawBusiness]:
        all_results = []
        for page_num in range(1, MAX_PAGES_PER_SEARCH + 1):
            self.log.info("Page %d", page_num)
            page_results = await self._extract_page_items(page, city, category)
            all_results.extend(page_results)

            if len(all_results) >= MAX_RESULTS_PER_PLATFORM:
                all_results = all_results[:MAX_RESULTS_PER_PLATFORM]
                break

            next_sel = self.selectors.get("next_page")
            if not next_sel:
                break
            next_btn = await page.query_selector(next_sel)
            if not next_btn:
                self.log.info("No more pages")
                break
            await next_btn.click()
            await page_delay()
        return all_results

    @abc.abstractmethod
    async def _extract_page_items(
        self, page, city: str, category: str
    ) -> list[RawBusiness]:
        pass

    async def _safe_text(self, element, selector: str) -> str:
        try:
            el = await element.query_selector(selector)
            if el:
                text = await el.inner_text()
                return text.strip()
        except Exception:
            pass
        return ""

    async def _element_exists(self, element, selector: str) -> bool:
        try:
            el = await element.query_selector(selector)
            return el is not None
        except Exception:
            return False

    async def _safe_page_text(self, page, selector: str) -> str:
        try:
            el = await page.query_selector(selector)
            if el:
                text = await el.inner_text()
                return text.strip()
        except Exception:
            pass
        return ""
