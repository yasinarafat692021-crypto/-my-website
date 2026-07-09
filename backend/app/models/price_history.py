"""
NoSQLDatabase: Product Price History (MongoDB)
Corresponds to `NoSQLDatabase` in the UML Class Diagram:
    +storePriceLog(int productId, float price, long timestamp)
"""
from datetime import datetime, timezone
from flask import current_app


class PriceHistoryStore:
    """Thin wrapper around the `price_logs` MongoDB collection."""

    COLLECTION_NAME = "price_logs"

    @staticmethod
    def _collection():
        return current_app.mongo_db[PriceHistoryStore.COLLECTION_NAME]

    @staticmethod
    def store_price_log(product_id: int, price: float, source: str = "daraz") -> str:
        """Insert a single price observation. Returns inserted document id as string."""
        doc = {
            "product_id": product_id,
            "price": price,
            "source": source,
            "timestamp": datetime.now(timezone.utc),
        }
        result = PriceHistoryStore._collection().insert_one(doc)
        return str(result.inserted_id)

    @staticmethod
    def get_history(product_id: int, limit: int = 100) -> list:
        """Return price history for a product, most recent first."""
        cursor = (
            PriceHistoryStore._collection()
            .find({"product_id": product_id}, {"_id": 0})
            .sort("timestamp", -1)
            .limit(limit)
        )
        history = list(cursor)
        for h in history:
            h["timestamp"] = h["timestamp"].isoformat()
        return history

    @staticmethod
    def get_latest_price(product_id: int) -> dict | None:
        doc = PriceHistoryStore._collection().find_one(
            {"product_id": product_id}, {"_id": 0}, sort=[("timestamp", -1)]
        )
        if doc:
            doc["timestamp"] = doc["timestamp"].isoformat()
        return doc

    @staticmethod
    def get_lowest_price(product_id: int) -> dict | None:
        doc = PriceHistoryStore._collection().find_one(
            {"product_id": product_id}, {"_id": 0}, sort=[("price", 1)]
        )
        if doc:
            doc["timestamp"] = doc["timestamp"].isoformat()
        return doc
