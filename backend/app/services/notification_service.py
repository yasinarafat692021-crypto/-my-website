"""
NotificationEngine — Application Layer component in architecture diagram.
Sends alerts via External Services: Mail Server (email) and Push Notification Service.
"""
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import requests
from flask import current_app

logger = logging.getLogger("chronocart.notification_engine")


class NotificationService:
    @staticmethod
    def send_price_drop_alert(user, product: dict, current_price: float, target_price: float) -> None:
        """Fan out a price-drop alert across the channels the user has enabled."""
        if getattr(user, "notify_email", True):
            NotificationService._send_email(user, product, current_price, target_price)
        if getattr(user, "notify_push", False) and getattr(user, "push_token", None):
            NotificationService._send_push(user, product, current_price, target_price)

    # --- Mail Server ---
    @staticmethod
    def _send_email(user, product: dict, current_price: float, target_price: float) -> None:
        cfg = current_app.config
        if not cfg.get("MAIL_USERNAME"):
            logger.info("MAIL_USERNAME not configured — skipping email send (dev mode). "
                        "Would have notified %s about %s dropping to %.2f",
                        user.email, product.get("name"), current_price)
            return

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Price Drop Alert: {product.get('name')}"
        msg["From"] = cfg["MAIL_DEFAULT_SENDER"]
        msg["To"] = user.email

        body = (
            f"Good news, {user.name}!\n\n"
            f"\"{product.get('name')}\" just dropped to {current_price:.2f} "
            f"(your target was {target_price:.2f}).\n\n"
            f"View it here: {product.get('url')}\n\n"
            f"— ChronoCart"
        )
        msg.attach(MIMEText(body, "plain"))

        try:
            with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"]) as server:
                if cfg.get("MAIL_USE_TLS"):
                    server.starttls()
                server.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
                server.send_message(msg)
            logger.info("Sent price-drop email to %s", user.email)
        except Exception as e:
            logger.error("Failed to send email to %s: %s", user.email, e)

    # --- Push Notification Service (placeholder, e.g. FCM/OneSignal) ---
    @staticmethod
    def _send_push(user, product: dict, current_price: float, target_price: float) -> None:
        cfg = current_app.config
        if not cfg.get("PUSH_SERVICE_ENABLED"):
            logger.info("Push service disabled — would have sent push to %s about %s",
                        user.push_token, product.get("name"))
            return

        payload = {
            "to": user.push_token,
            "title": "Price Drop Alert",
            "body": f"{product.get('name')} dropped to {current_price:.2f}!",
        }
        try:
            # Placeholder endpoint — swap for your actual push provider (FCM, OneSignal, etc.)
            requests.post(
                "https://api.push-provider.example.com/send",
                json=payload,
                headers={"Authorization": f"Bearer {cfg['PUSH_SERVICE_API_KEY']}"},
                timeout=5,
            )
            logger.info("Sent push notification to user %s", user.user_id)
        except Exception as e:
            logger.error("Failed to send push notification: %s", e)
