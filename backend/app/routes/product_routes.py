"""
API Controller routes: /api/products/*
Maps to "Product Data Aggregator" in the architecture diagram.
"""
from flask import Blueprint, request, jsonify

from app.models.watchlist import Product
from app.models.price_history import PriceHistoryStore

product_bp = Blueprint("products", __name__)


@product_bp.route("", methods=["GET"])
def list_products():
    products = Product.query.all()
    return jsonify({"products": [p.to_dict() for p in products]}), 200


@product_bp.route("/<int:product_id>", methods=["GET"])
def get_product(product_id):
    product = Product.query.get(product_id)
    if not product:
        return jsonify({"error": "Product not found."}), 404
    return jsonify({"product": product.to_dict()}), 200


@product_bp.route("/<int:product_id>/history", methods=["GET"])
def get_price_history(product_id):
    product = Product.query.get(product_id)
    if not product:
        return jsonify({"error": "Product not found."}), 404

    limit = request.args.get("limit", default=100, type=int)
    history = PriceHistoryStore.get_history(product_id, limit=limit)
    lowest = PriceHistoryStore.get_lowest_price(product_id)

    return jsonify({
        "product": product.to_dict(),
        "history": history,
        "lowest_price_seen": lowest,
    }), 200
