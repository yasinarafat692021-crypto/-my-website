"""
IPriceScraper interface — UML Class Diagram:
    <<interface>> IPriceScraper
        +scrapePrice(String url) : float

Every concrete scraper (DarazScraper, etc.) must implement scrape_price().
"""
from abc import ABC, abstractmethod


class ScraperError(Exception):
    """Raised when a scraper cannot retrieve or parse a price."""
    pass


class IPriceScraper(ABC):
    @abstractmethod
    def scrape_price(self, url: str) -> dict:
        """
        Fetch the current price (and basic metadata) for a product URL.

        Returns:
            dict with keys: price (float), name (str), image_url (str|None)
        Raises:
            ScraperError if the page can't be fetched or parsed.
        """
        raise NotImplementedError

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """Return True if this scraper knows how to handle the given URL."""
        raise NotImplementedError
