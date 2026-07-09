"""
WatchlistProcessor — UML Class Diagram:
    +processProductAddition(int productId)
    +getActiveAlerts(int userId)
"""
from app import db
from app.models.watchlist import Product, WatchlistItem
from app.models.price_history import PriceHistoryStore


class WatchlistError(Exception):
    pass


class WatchlistService:
    @staticmethod
    def process_product_addition(
        user_id: int, product_url: str, product_name: str | None,
        source: str, target_price: float | None
    ) -> WatchlistItem:
        """Add a product (creating it if new) to a user's watchlist."""
        product = Product.query.filter_by(url=product_url).first()
        if not product:
            product = Product(name=product_name or product_url, url=product_url, source=source)
            db.session.add(product)
            db.session.commit()

        existing = WatchlistItem.query.filter_by(
            user_id=user_id, product_id=product.product_id
        ).first()
        if existing:
            raise WatchlistError("This product is already in your watchlist.")

        item = WatchlistItem(
            user_id=user_id,
            product_id=product.product_id,
            target_price=target_price,
            is_active=True,
        )
        db.session.add(item)
        db.session.commit()
        return item

    @staticmethod
    def remove_item(user_id: int, watchlist_id: int) -> None:
        item = WatchlistItem.query.filter_by(
            watchlist_id=watchlist_id, user_id=user_id
        ).first()
        if not item:
            raise WatchlistError("Watchlist item not found.")
        db.session.delete(item)
        db.session.commit()

    @staticmethod
    def get_user_watchlist(user_id: int) -> list[dict]:
        items = WatchlistItem.query.filter_by(user_id=user_id).all()
        result = []
        for item in items:
            data = item.to_dict()
            data["price_history"] = PriceHistoryStore.get_history(item.product_id, limit=30)
            result.append(data)
        return result

    @staticmethod
    def get_active_alerts(user_id: int) -> list[dict]:
        """
        Returns watchlist items where the current price has dropped to/below
        the user's target_price — i.e. items that should trigger a notification.
        """
        items = WatchlistItem.query.filter_by(user_id=user_id, is_active=True).all()
        alerts = []
        for item in items:
            if item.target_price is None:
                continue
            latest = PriceHistoryStore.get_latest_price(item.product_id)
            if latest and latest["price"] <= item.target_price:
                alerts.append({
                    "watchlist_id": item.watchlist_id,
                    "product": item.product.to_dict(),
                    "target_price": item.target_price,
                    "current_price": latest["price"],
                })
        return alerts

    @staticmethod
    def update_target_price(user_id: int, watchlist_id: int, target_price: float) -> WatchlistItem:
        item = WatchlistItem.query.filter_by(
            watchlist_id=watchlist_id, user_id=user_id
        ).first()
        if not item:
            raise WatchlistError("Watchlist item not found.")
        item.target_price = target_price
        db.session.commit()
        return item
