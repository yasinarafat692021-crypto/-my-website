"""
API Controller routes: /api/watchlist/*
Maps to "Watchlist Processor" / "Watchlist Manager" in the diagrams.
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.services.watchlist_service import WatchlistService, WatchlistError
from app.scrapers import get_scraper_for_url, ScraperError

watchlist_bp = Blueprint("watchlist", __name__)


@watchlist_bp.route("", methods=["GET"])
@jwt_required()
def get_watchlist():
    user_id = int(get_jwt_identity())
    items = WatchlistService.get_user_watchlist(user_id)
    return jsonify({"watchlist": items}), 200


@watchlist_bp.route("", methods=["POST"])
@jwt_required()
def add_to_watchlist():
    """processProductAddition(int productId) — but accepts a raw URL since
    the frontend lets users paste a product link they want to track."""
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    product_url = (data.get("url") or "").strip()
    target_price = data.get("target_price")

    if not product_url:
        return jsonify({"error": "Product URL is required."}), 400

    try:
        scraper = get_scraper_for_url(product_url)
    except ScraperError as e:
        return jsonify({"error": str(e)}), 400

    source = "daraz" if "daraz" in product_url else "unknown"

    try:
        item = WatchlistService.process_product_addition(
            user_id=user_id,
            product_url=product_url,
            product_name=data.get("name"),
            source=source,
            target_price=float(target_price) if target_price else None,
        )
        return jsonify({"message": "Added to watchlist.", "item": item.to_dict()}), 201
    except WatchlistError as e:
        return jsonify({"error": str(e)}), 409


@watchlist_bp.route("/<int:watchlist_id>", methods=["DELETE"])
@jwt_required()
def remove_from_watchlist(watchlist_id):
    user_id = int(get_jwt_identity())
    try:
        WatchlistService.remove_item(user_id, watchlist_id)
        return jsonify({"message": "Removed from watchlist."}), 200
    except WatchlistError as e:
        return jsonify({"error": str(e)}), 404


@watchlist_bp.route("/<int:watchlist_id>/target-price", methods=["PUT"])
@jwt_required()
def update_target_price(watchlist_id):
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    target_price = data.get("target_price")

    if target_price is None:
        return jsonify({"error": "target_price is required."}), 400

    try:
        item = WatchlistService.update_target_price(user_id, watchlist_id, float(target_price))
        return jsonify({"message": "Target price updated.", "item": item.to_dict()}), 200
    except WatchlistError as e:
        return jsonify({"error": str(e)}), 404


@watchlist_bp.route("/alerts", methods=["GET"])
@jwt_required()
def get_active_alerts():
    """getActiveAlerts(int userId)"""
    user_id = int(get_jwt_identity())
    alerts = WatchlistService.get_active_alerts(user_id)
    return jsonify({"alerts": alerts}), 200
