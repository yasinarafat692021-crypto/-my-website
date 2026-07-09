"""
Glue logic: after a scraping cycle, check which watchlist items crossed
their target price and fire notifications. Lives separately from
ScraperService/NotificationService to keep each class single-purpose,
matching the clean separation in the class diagram.
"""
import logging

from app.models.watchlist import WatchlistItem
from app.models.price_history import PriceHistoryStore
from app.models.user import User
from app.services.notification_service import NotificationService

logger = logging.getLogger("chronocart.alert_checker")


def check_and_notify_for_product(product) -> int:
    """
    After scraping `product`, find all active watchlist entries for it whose
    target_price has been met, and notify those users. Returns count notified.
    """
    latest = PriceHistoryStore.get_latest_price(product.product_id)
    if not latest:
        return 0

    items = WatchlistItem.query.filter_by(
        product_id=product.product_id, is_active=True
    ).all()

    notified = 0
    for item in items:
        if item.target_price is not None and latest["price"] <= item.target_price:
            user = User.query.get(item.user_id)
            if user:
                NotificationService.send_price_drop_alert(
                    user=user,
                    product=product.to_dict(),
                    current_price=latest["price"],
                    target_price=item.target_price,
                )
                notified += 1
    return notified
