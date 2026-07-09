"""
RelationalDatabase: Product & WatchlistItem tables.
Product = metadata only (name, url, source). Actual price history lives in MongoDB.
WatchlistItem links a User to a Product with an optional target price alert.
"""
from datetime import datetime, timezone
from app import db


class Product(db.Model):
    __tablename__ = "products"

    product_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(255), nullable=False)
    url = db.Column(db.String(1024), unique=True, nullable=False)
    source = db.Column(db.String(50), nullable=False, default="daraz")  # e.g. "daraz"
    image_url = db.Column(db.String(1024), nullable=True)
    last_known_price = db.Column(db.Float, nullable=True)
    last_scraped_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    watchlist_items = db.relationship(
        "WatchlistItem", backref="product", lazy=True, cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "name": self.name,
            "url": self.url,
            "source": self.source,
            "image_url": self.image_url,
            "last_known_price": self.last_known_price,
            "last_scraped_at": self.last_scraped_at.isoformat() if self.last_scraped_at else None,
        }


class WatchlistItem(db.Model):
    __tablename__ = "watchlist_items"

    watchlist_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.product_id"), nullable=False)
    target_price = db.Column(db.Float, nullable=True)  # alert when price <= target_price
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint("user_id", "product_id", name="uq_user_product"),
    )

    def to_dict(self) -> dict:
        return {
            "watchlist_id": self.watchlist_id,
            "user_id": self.user_id,
            "product": self.product.to_dict() if self.product else None,
            "target_price": self.target_price,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
