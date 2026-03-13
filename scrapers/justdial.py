from scrapers.base import BaseScraper, RawBusiness
from utils.delay import detail_delay


class JustDialScraper(BaseScraper):
    platform_name = "justdial"

    async def _extract_listings(self, page, city, category):
        return await self._paginate_and_collect(page, city, category)

    async def _extract_page_items(self, page, city, category):
        """JustDial aggressively blocks headless browsers with HTTP/2 protocol
        errors and TLS fingerprinting. This scraper may return 0 results.
        If JustDial becomes accessible, the selectors below should work
        with their current page structure."""
        results = []
        items = await page.query_selector_all(self.selectors["result_item"])
        self.log.info("Found %d items on page", len(items))

        for item in items:
            try:
                name = await self._safe_text(item, self.selectors["business_name"])
                phone = await self._decode_phone(page, item)
                has_website = await self._element_exists(
                    item, self.selectors["website_link"]
                )

                email = ""
                email_el = await item.query_selector(self.selectors["email_link"])
                if email_el:
                    href = await email_el.get_attribute("href")
                    if href and href.startswith("mailto:"):
                        email = href[7:]

                address = await self._safe_text(item, self.selectors["address_text"])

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
                await detail_delay()
            except Exception as e:
                self.log.warning("Error extracting item: %s", e)
                continue
        return results

    async def _decode_phone(self, page, item) -> str:
        """Decode JustDial's CSS pseudo-element encoded phone numbers."""
        container = await item.query_selector(self.selectors["phone_container"])
        if not container:
            return ""

        digit_spans = await container.query_selector_all(
            self.selectors["phone_digit"]
        )
        digits = []
        for span in digit_spans:
            try:
                content = await page.evaluate(
                    """
                    (el) => {
                        const style = window.getComputedStyle(el, '::after');
                        return style.getPropertyValue('content');
                    }
                """,
                    span,
                )
                if content and content != "none":
                    digit = content.strip("'\"")
                    if digit.isdigit():
                        digits.append(digit)
            except Exception:
                continue

        return "".join(digits)
