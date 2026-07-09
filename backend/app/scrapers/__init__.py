from app.scrapers.base_scraper import IPriceScraper, ScraperError
from app.scrapers.daraz_scraper import DarazScraper

# Registry of available scrapers. Add new scrapers here as new IPriceScraper
# implementations (e.g. AmazonScraper, EvalyScraper) are added.
AVAILABLE_SCRAPERS: list[IPriceScraper] = [
    DarazScraper(),
]


def get_scraper_for_url(url: str) -> IPriceScraper:
    for scraper in AVAILABLE_SCRAPERS:
        if scraper.can_handle(url):
            return scraper
    raise ScraperError(f"No scraper available that can handle URL: {url}")
