from scrapers.base import BaseScraper, RawBusiness
from utils.delay import detail_delay


class IndiaMARTScraper(BaseScraper):
    platform_name = "indiamart"

    def build_url(self, city, category):
        query = category.replace(" ", "+")
        return self.config["url_template"].format(query=query, city=city.lower())

    async def _extract_listings(self, page, city, category):
        """IndiaMART's search results are client-side rendered and the page
        often serves an empty shell to headless browsers. This scraper may
        return 0 results. If IndiaMART becomes accessible, the selectors
        below should work with their current page structure."""
        return await self._paginate_and_collect(page, city, category)

    async def _extract_page_items(self, page, city, category):
        results = []
        items = await page.query_selector_all(self.selectors["result_item"])
        self.log.info("Found %d items on page", len(items))

        for item in items:
            try:
                name = await self._safe_text(item, self.selectors["business_name"])

                phone = ""
                view_btn = await item.query_selector(
                    self.selectors["view_number_btn"]
                )
                if view_btn:
                    try:
                        await view_btn.click()
                        await detail_delay()
                        phone = await self._safe_text(
                            item, self.selectors["phone_text"]
                        )
                    except Exception:
                        pass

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
            except Exception as e:
                self.log.warning("Error extracting item: %s", e)
                continue
        return results
