"""
ScraperService — UML Class Diagram (Core Tracking Pipeline):
    +startScrapingCycle()
    -normalizeData(String rawData)

Orchestrates: pull all watched products -> invoke the right IPriceScraper ->
normalize/store result -> log to NoSQL DB -> trigger notification checks.

This corresponds to "Price Scraper Service" + "E-Commerce Target Manager
(Scraper Core)" + "Wait (Wait Service)" boxes in the architecture diagram:
the target manager is `_get_target_products`, the wait/scheduling logic is
handled by the APScheduler job configured in run.py.
"""
import logging
from datetime import datetime, timezone

from app import db
from app.models.watchlist import Product
from app.models.price_history import PriceHistoryStore
from app.scrapers import get_scraper_for_url, ScraperError
from app.services.alert_checker import check_and_notify_for_product

logger = logging.getLogger("chronocart.scraper_service")


class ScraperService:
    @staticmethod
    def start_scraping_cycle() -> dict:
        """
        Run one full scraping pass over every tracked product
        ("E-Commerce Target Manager" responsibility).
        Returns a summary dict of {scraped, failed, alerts_triggered}.
        """
        products = Product.query.all()
        scraped, failed = 0, 0

        for product in products:
            try:
                raw_result = ScraperService._invoke_scraper(product.url)
                normalized = ScraperService._normalize_data(raw_result)
                ScraperService._persist_result(product, normalized)
                scraped += 1
            except ScraperError as e:
                logger.warning("Scrape failed for product %s (%s): %s",
                                product.product_id, product.url, e)
                failed += 1
            except Exception as e:  # defensive: never let one bad product kill the cycle
                logger.error("Unexpected error scraping product %s: %s",
                              product.product_id, e)
                failed += 1

        return {"scraped": scraped, "failed": failed, "total": len(products)}

    @staticmethod
    def scrape_single_product(product_id: int) -> dict:
        product = Product.query.get(product_id)
        if not product:
            raise ScraperError(f"Product {product_id} not found.")

        raw_result = ScraperService._invoke_scraper(product.url)
        normalized = ScraperService._normalize_data(raw_result)
        ScraperService._persist_result(product, normalized)
        return normalized

    # --- internal pipeline steps ---

    @staticmethod
    def _invoke_scraper(url: str) -> dict:
        scraper = get_scraper_for_url(url)
        return scraper.scrape_price(url)

    @staticmethod
    def _normalize_data(raw_result: dict) -> dict:
        """normalizeData(String rawData): clean/round price, strip whitespace from name."""
        price = raw_result.get("price")
        if price is not None:
            price = round(float(price), 2)
        name = (raw_result.get("name") or "").strip() or None
        return {
            "price": price,
            "name": name,
            "image_url": raw_result.get("image_url"),
        }

    @staticmethod
    def _persist_result(product: Product, normalized: dict) -> None:
        # Log to NoSQL price history
        PriceHistoryStore.store_price_log(
            product_id=product.product_id,
            price=normalized["price"],
            source=product.source,
        )
        # Update cached fields on the relational Product row
        product.last_known_price = normalized["price"]
        product.last_scraped_at = datetime.now(timezone.utc)
        if normalized.get("name"):
            product.name = normalized["name"]
        if normalized.get("image_url"):
            product.image_url = normalized["image_url"]
        db.session.commit()

        # Check if any watchlist alerts should fire now that we have a fresh price
        check_and_notify_for_product(product)
