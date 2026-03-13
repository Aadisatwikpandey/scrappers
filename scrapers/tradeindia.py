import re

from scrapers.base import BaseScraper, RawBusiness
from utils.delay import detail_delay


class TradeIndiaScraper(BaseScraper):
    platform_name = "tradeindia"

    def build_url(self, city, category):
        query = category.replace(" ", "+")
        return self.config["url_template"].format(query=query, city=city.lower())

    async def _extract_listings(self, page, city, category):
        results = []

        # Product cards contain company info
        cards = await page.query_selector_all(self.selectors["result_item"])
        self.log.info("Found %d cards", len(cards))

        for card in cards:
            try:
                # Get company name
                name_el = await card.query_selector(
                    self.selectors["business_name"]
                )
                if not name_el:
                    continue
                name = (await name_el.inner_text()).strip()
                if not name:
                    continue

                # Get company profile link
                profile_link = await card.query_selector(
                    self.selectors["company_link"]
                )
                profile_url = None
                if profile_link:
                    profile_url = await profile_link.get_attribute("href")

                # Try to get phone by visiting the profile page
                phone = ""
                email = ""
                has_website = False

                if profile_url:
                    self.log.info("Visiting profile: %s", name)
                    phone, email, has_website = await self._scrape_profile(
                        page, profile_url
                    )

                results.append(
                    RawBusiness(
                        name=name,
                        phone=phone,
                        email=email,
                        address="",
                        city=city,
                        category=category,
                        has_website=has_website,
                        source_platform=self.platform_name,
                    )
                )
                await detail_delay()
            except Exception as e:
                self.log.warning("Error extracting card: %s", e)
                continue

        return results

    async def _scrape_profile(self, page, url):
        phone = ""
        email = ""
        has_website = False
        try:
            current_url = page.url
            await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            await detail_delay()

            # Phone from tel: links
            tel_els = await page.query_selector_all(
                self.selectors.get("profile_phone", "a[href^='tel:']")
            )
            for el in tel_els:
                href = await el.get_attribute("href") or ""
                if href.startswith("tel:"):
                    raw = href[4:]
                    digits = re.sub(r"\D", "", raw)
                    if len(digits) >= 10:
                        phone = raw
                        break

            # Email from mailto: links
            email_els = await page.query_selector_all(
                self.selectors.get("profile_email", "a[href^='mailto:']")
            )
            for el in email_els:
                href = await el.get_attribute("href") or ""
                if href.startswith("mailto:"):
                    email = href[7:]
                    break

            # Website check
            ws_sel = self.selectors.get("profile_website", "")
            if ws_sel:
                ws_el = await page.query_selector(ws_sel)
                has_website = ws_el is not None

            # Navigate back to search results
            await page.goto(current_url, wait_until="domcontentloaded", timeout=20000)
            await detail_delay()
        except Exception as e:
            self.log.warning("Error scraping profile %s: %s", url, e)

        return phone, email, has_website

    async def _extract_page_items(self, page, city, category):
        return []
