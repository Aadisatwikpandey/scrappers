import re

from scrapers.base import BaseScraper, RawBusiness
from utils.delay import detail_delay


class SulekhaScraper(BaseScraper):
    platform_name = "sulekha"

    def build_url(self, city: str, category: str) -> str:
        slug = category.lower().replace(" ", "-")
        return self.config["url_template"].format(
            category=slug, city=city.lower()
        )

    async def _extract_listings(self, page, city, category):
        # Phase 1: Collect all card data before navigating away
        cards = await page.query_selector_all(self.selectors["result_item"])
        self.log.info("Found %d business cards", len(cards))

        card_data = []
        for card in cards:
            try:
                name = await card.get_attribute(
                    self.selectors["business_name_attr"]
                ) or ""
                name = name.strip()
                if not name:
                    continue

                profile_el = await card.query_selector(
                    self.selectors["profile_link"]
                )
                if not profile_el:
                    continue
                profile_url = await profile_el.get_attribute("href")
                if not profile_url:
                    continue

                locality = await self._safe_text(card, self.selectors["locality"])
                card_data.append((name, profile_url, locality))
            except Exception as e:
                self.log.warning("Error reading card: %s", e)
                continue

        self.log.info("Collected %d profile URLs", len(card_data))

        # Phase 2: Visit each profile page
        results = []
        for name, profile_url, locality in card_data:
            self.log.info("Visiting profile: %s", name)
            business = await self._scrape_profile(
                page, profile_url, name, locality, city, category
            )
            if business:
                results.append(business)
            await detail_delay()

        return results

    async def _scrape_profile(self, page, url, name, locality, city, category):
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            await detail_delay()

            # Extract phone from tel: links
            phone = ""
            phone_els = await page.query_selector_all(
                self.selectors["profile_phone"]
            )
            for el in phone_els:
                href = await el.get_attribute("href") or ""
                if href.startswith("tel:"):
                    raw = href[4:]
                    # Skip Sulekha virtual numbers (080698...)
                    digits = re.sub(r"\D", "", raw)
                    if not digits.startswith("080698"):
                        phone = raw
                        break

            # If only virtual number found, still use it
            if not phone and phone_els:
                href = await phone_els[0].get_attribute("href") or ""
                if href.startswith("tel:"):
                    phone = href[4:]

            # Extract email
            email = ""
            email_els = await page.query_selector_all(
                self.selectors["profile_email"]
            )
            for el in email_els:
                href = await el.get_attribute("href") or ""
                if href.startswith("mailto:"):
                    email = href[7:]
                    break

            # Check for website (external links that aren't sulekha/google)
            has_website = False
            all_links = await page.query_selector_all(
                "a[rel='nofollow'][href^='http']"
            )
            for link in all_links:
                href = await link.get_attribute("href") or ""
                if (
                    href
                    and "sulekha.com" not in href
                    and "google.com" not in href
                    and "facebook.com" not in href
                    and "youtube.com" not in href
                ):
                    text = await link.inner_text() or ""
                    # Only count as website if it looks like a real site link
                    if "website" in text.lower() or "visit" in text.lower():
                        has_website = True
                        break

            address = locality or city

            return RawBusiness(
                name=name,
                phone=phone,
                email=email,
                address=address,
                city=city,
                category=category,
                has_website=has_website,
                source_platform=self.platform_name,
            )
        except Exception as e:
            self.log.warning("Error scraping profile %s: %s", url, e)
            return None

    async def _extract_page_items(self, page, city, category):
        return []
