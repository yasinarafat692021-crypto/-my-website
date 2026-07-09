"""
DarazScraper — UML Class Diagram concrete implementation of IPriceScraper.

Strategy:
  1. Fetch the product page HTML with browser-like headers.
  2. Daraz product pages embed a `window.pdpData = {...}` JSON blob inside a
     <script> tag containing structured product/price data. We extract and
     parse that first — it's far more reliable than scraping rendered HTML,
     since Daraz's visible markup/class names change frequently and a lot of
     content is injected client-side via JS.
  3. If the JSON blob isn't found (page structure changed, bot-blocked, etc.)
     fall back to regex/HTML heuristics on the raw page.

NOTE: Daraz actively guards against scraping (bot detection, frequently
changing markup, JS-rendered content). This scraper is a genuine best-effort
implementation, not a guaranteed-working one — see README for details and
mitigation tips (proxies, headless browser, rate limiting).
"""
import json
import re
import requests
from bs4 import BeautifulSoup

from app.scrapers.base_scraper import IPriceScraper, ScraperError


class DarazScraper(IPriceScraper):
    DOMAIN_PATTERNS = ("daraz.com.bd", "daraz.pk", "daraz.com.np", "daraz.lk")

    def __init__(self, timeout: int = 15, user_agent: str | None = None):
        self.timeout = timeout
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )

    # --- IPriceScraper interface ---

    def can_handle(self, url: str) -> bool:
        return any(domain in url for domain in self.DOMAIN_PATTERNS)

    def scrape_price(self, url: str) -> dict:
        html = self._fetch_html(url)

        result = self._extract_from_pdp_data(html)
        if result is None:
            result = self._extract_from_html_fallback(html)

        if result is None or result.get("price") is None:
            raise ScraperError(
                f"Could not extract price from page. Daraz's page structure "
                f"may have changed, or the request was blocked. URL: {url}"
            )

        return result

    # --- internal helpers ---

    def _fetch_html(self, url: str) -> str:
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Connection": "keep-alive",
        }
        try:
            resp = requests.get(url, headers=headers, timeout=self.timeout)
            resp.raise_for_status()
        except requests.RequestException as e:
            raise ScraperError(f"Failed to fetch URL {url}: {e}") from e
        return resp.text

    def _extract_from_pdp_data(self, html: str) -> dict | None:
        """Extract product info from the embedded `window.pdpData = {...}` blob."""
        match = re.search(r"window\.pdpData\s*=\s*(\{.*?\});", html, re.DOTALL)
        if not match:
            return None

        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            return None

        try:
            root = data.get("root", {})
            fields = root.get("fields", {})
            sku_data = root.get("skuInfos", [{}])[0] if root.get("skuInfos") else {}

            name = fields.get("title") or root.get("title")
            price_raw = (
                sku_data.get("price")
                or fields.get("skuId", {}).get("price")
                or fields.get("price")
            )
            image_url = None
            images = root.get("images") or fields.get("images")
            if images and isinstance(images, list):
                image_url = images[0]

            price = self._parse_price(price_raw) if price_raw else None
            if price is None:
                return None

            return {"price": price, "name": name, "image_url": image_url}
        except (KeyError, IndexError, TypeError):
            return None

    def _extract_from_html_fallback(self, html: str) -> dict | None:
        """Best-effort fallback using visible HTML when pdpData isn't present."""
        soup = BeautifulSoup(html, "html.parser")

        # Common Daraz price class names (subject to change without notice)
        price_selectors = [
            ("span", {"class": re.compile(r"pdp-price", re.I)}),
            ("span", {"class": re.compile(r"price", re.I)}),
        ]
        price = None
        for tag, attrs in price_selectors:
            el = soup.find(tag, attrs=attrs)
            if el and el.text.strip():
                price = self._parse_price(el.text)
                if price is not None:
                    break

        title_el = soup.find("h1") or soup.find("title")
        name = title_el.text.strip() if title_el else None

        image_el = soup.find("img", attrs={"class": re.compile(r"gallery|pdp-mod", re.I)})
        image_url = image_el.get("src") if image_el else None

        if price is None:
            return None

        return {"price": price, "name": name, "image_url": image_url}

    @staticmethod
    def _parse_price(raw) -> float | None:
        """Parse a price like 'Tk 2,999' or '৳2,999' or 2999.0 into a float."""
        if isinstance(raw, (int, float)):
            return float(raw)
        if not isinstance(raw, str):
            return None
        cleaned = re.sub(r"[^\d.]", "", raw)
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
