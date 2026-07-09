"""
ChronoCart entry point.

Starts the Flask API and the background scraping scheduler ("Wait" /
"Wait Service" box in the Core Price Tracking Pipeline). The scheduler
calls ScraperService.start_scraping_cycle() on a fixed interval so price
history accumulates even when no one is actively using the dashboard.
"""
import logging
from apscheduler.schedulers.background import BackgroundScheduler

from app import create_app
from config import Config

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("chronocart.run")

app = create_app()


def scheduled_scrape_job():
    with app.app_context():
        from app.services.scraper_service import ScraperService
        logger.info("Starting scheduled scraping cycle...")
        summary = ScraperService.start_scraping_cycle()
        logger.info("Scheduled scraping cycle complete: %s", summary)


def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        scheduled_scrape_job,
        "interval",
        seconds=app.config["SCRAPE_INTERVAL_SECONDS"],
        id="price_scraping_cycle",
        next_run_time=None,  # don't fire immediately on startup; wait one full interval
    )
    scheduler.start()
    logger.info(
        "Scraping scheduler started (every %s seconds).",
        app.config["SCRAPE_INTERVAL_SECONDS"],
    )
    return scheduler


if __name__ == "__main__":
    start_scheduler()
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)
