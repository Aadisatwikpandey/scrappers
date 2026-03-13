import argparse
import asyncio
import sys

from browser.manager import BrowserManager
from config.settings import CATEGORIES, CITIES, PLATFORMS
from pipeline.csv_writer import write_csv
from pipeline.deduplicator import deduplicate
from pipeline.validator import filter_records
from scrapers.base import RawBusiness
from scrapers.google_maps import GoogleMapsScraper
from scrapers.indiamart import IndiaMARTScraper
from scrapers.justdial import JustDialScraper
from scrapers.sulekha import SulekhaScraper
from scrapers.tradeindia import TradeIndiaScraper
from utils.logger import get_logger

log = get_logger("main")

SCRAPER_MAP = {
    "google_maps": GoogleMapsScraper,
    "justdial": JustDialScraper,
    "sulekha": SulekhaScraper,
    "indiamart": IndiaMARTScraper,
    "tradeindia": TradeIndiaScraper,
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Multi-platform Indian business directory scraper"
    )
    parser.add_argument(
        "--platforms",
        nargs="+",
        default=PLATFORMS,
        choices=SCRAPER_MAP.keys(),
        help="Platforms to scrape",
    )
    parser.add_argument(
        "--cities",
        nargs="+",
        default=CITIES,
        help="Cities to search",
    )
    parser.add_argument(
        "--categories",
        nargs="+",
        default=CATEGORIES,
        help="Business categories to search",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        default=True,
        help="Run browser in headless mode (default: True)",
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Run browser with visible window",
    )
    return parser.parse_args()


async def run(platforms, cities, categories):
    browser = BrowserManager()
    await browser.start()

    all_records: list[RawBusiness] = []

    try:
        for platform_name in platforms:
            scraper_cls = SCRAPER_MAP.get(platform_name)
            if not scraper_cls:
                log.warning("Unknown platform: %s", platform_name)
                continue

            scraper = scraper_cls(browser)
            for city in cities:
                for category in categories:
                    try:
                        records = await scraper.scrape(city, category)
                        all_records.extend(records)
                        log.info(
                            "Collected %d from %s/%s/%s (running total: %d)",
                            len(records),
                            platform_name,
                            city,
                            category,
                            len(all_records),
                        )
                    except Exception as e:
                        log.error(
                            "Failed %s/%s/%s: %s", platform_name, city, category, e
                        )
                        continue
    finally:
        await browser.close()

    log.info("Total raw records: %d", len(all_records))

    # Pipeline: validate -> deduplicate -> write
    valid = filter_records(all_records)
    unique = deduplicate(valid)
    write_csv(unique)

    log.info("Done. %d unique businesses written to CSV.", len(unique))


def main():
    args = parse_args()

    if args.no_headless:
        import config.settings
        config.settings.HEADLESS = False

    log.info("Platforms: %s", args.platforms)
    log.info("Cities: %s", args.cities)
    log.info("Categories: %s", args.categories)

    asyncio.run(run(args.platforms, args.cities, args.categories))


if __name__ == "__main__":
    main()
