import asyncio

from scrapers.base import BaseScraper, RawBusiness
from utils.delay import detail_delay, page_delay


class GoogleMapsScraper(BaseScraper):
    platform_name = "google_maps"

    async def _extract_listings(self, page, city, category):
        results = []
        feed = await page.query_selector(self.selectors["feed_container"])
        if not feed:
            self.log.warning("No feed container found")
            return results

        seen_names = set()
        max_scrolls = self.config.get("max_scrolls", 20)
        scroll_pause = self.config.get("scroll_pause", 2)

        for scroll_num in range(max_scrolls):
            # Scroll the feed container
            await feed.evaluate("el => el.scrollTo(0, el.scrollHeight)")
            await asyncio.sleep(scroll_pause)

            links = await page.query_selector_all(self.selectors["result_item"])
            new_count = 0

            for link in links:
                try:
                    aria = await link.get_attribute("aria-label") or ""
                    if not aria or aria in seen_names:
                        continue
                    seen_names.add(aria)
                    new_count += 1

                    # Click into the detail panel
                    await link.click()
                    await detail_delay()

                    name = aria
                    phone = await self._safe_page_text(
                        page, self.selectors["phone_text"]
                    )
                    has_website = (
                        await page.query_selector(self.selectors["website_link"])
                        is not None
                    )

                    email = ""
                    email_el = await page.query_selector(
                        self.selectors["email_link"]
                    )
                    if email_el:
                        href = await email_el.get_attribute("href")
                        if href and href.startswith("mailto:"):
                            email = href[7:]

                    address = await self._safe_page_text(
                        page, self.selectors.get("address_text", "")
                    )

                    if name:
                        results.append(
                            RawBusiness(
                                name=name,
                                phone=phone,
                                email=email,
                                address=address,
                                city=city,
                                category=category,
                                has_website=has_website,
                                source_platform=self.platform_name,
                            )
                        )

                    # Go back to list
                    back_btn = await page.query_selector(
                        self.selectors["back_button"]
                    )
                    if back_btn:
                        await back_btn.click()
                        await asyncio.sleep(1)

                except Exception as e:
                    self.log.warning("Error on detail: %s", e)
                    # Try to recover by going back
                    try:
                        back_btn = await page.query_selector(
                            self.selectors["back_button"]
                        )
                        if back_btn:
                            await back_btn.click()
                            await asyncio.sleep(1)
                    except Exception:
                        pass
                    continue

            self.log.info(
                "Scroll %d: %d new items (total %d)",
                scroll_num + 1,
                new_count,
                len(results),
            )
            if new_count == 0:
                break
            await page_delay()

        return results

    async def _extract_page_items(self, page, city, category):
        return []
