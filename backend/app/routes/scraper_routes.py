"""
API Controller routes: /api/scraper/*
Manual triggers for the Core Price Tracking Pipeline (normally run on a
schedule by the Wait/scheduler service in run.py).
"""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.services.scraper_service import ScraperService
from app.scrapers import ScraperError

scraper_bp = Blueprint("scraper", __name__)


@scraper_bp.route("/run", methods=["POST"])
@jwt_required()
def run_scraping_cycle():
    """startScrapingCycle() — manually trigger a full pass over tracked products."""
    summary = ScraperService.start_scraping_cycle()
    return jsonify({"message": "Scraping cycle complete.", "summary": summary}), 200


@scraper_bp.route("/run/<int:product_id>", methods=["POST"])
@jwt_required()
def run_single_scrape(product_id):
    try:
        result = ScraperService.scrape_single_product(product_id)
        return jsonify({"message": "Scrape successful.", "result": result}), 200
    except ScraperError as e:
        return jsonify({"error": str(e)}), 502
