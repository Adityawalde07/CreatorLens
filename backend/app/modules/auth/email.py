"""Transactional email service using SMTP (Mailpit in dev) with offline test outbox."""

from __future__ import annotations

import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import get_settings
from app.core.constants import PRODUCT_NAME
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class OutboxMessage:
    to_email: str
    subject: str
    body: str
    token: str | None = None


_TEST_OUTBOX: list[OutboxMessage] = []


def get_test_outbox() -> list[OutboxMessage]:
    return _TEST_OUTBOX


def clear_test_outbox() -> None:
    _TEST_OUTBOX.clear()


def send_transactional_email(
    *,
    to_email: str,
    subject: str,
    body: str,
    token_for_test_outbox: str | None = None,
) -> None:
    """Send an email via SMTP, falling back to in-memory outbox in local/test when SMTP is down."""
    settings = get_settings()
    if settings.APP_ENV == "test":
        _TEST_OUTBOX.append(
            OutboxMessage(
                to_email=to_email,
                subject=subject,
                body=body,
                token=token_for_test_outbox,
            )
        )
        return

    msg = EmailMessage()
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=5) as smtp:
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                smtp.starttls()
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(msg)
    except Exception as exc:
        if settings.APP_ENV == "local":
            _TEST_OUTBOX.append(
                OutboxMessage(
                    to_email=to_email,
                    subject=subject,
                    body=body,
                    token=token_for_test_outbox,
                )
            )
            logger.info("smtp_unavailable_local_outbox", reason=type(exc).__name__)
        else:
            logger.error("smtp_delivery_failed", reason=type(exc).__name__)
            raise


def send_verification_email(to_email: str, token: str) -> None:
    settings = get_settings()
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={token}"
    send_transactional_email(
        to_email=to_email,
        subject=f"Verify your email for {PRODUCT_NAME}",
        body=(
            f"Welcome to {PRODUCT_NAME}!\n\n"
            f"Please verify your email address by opening this link (valid for 24 hours):\n"
            f"{verify_url}\n\n"
            "If you did not create this account, you can ignore this email."
        ),
        token_for_test_outbox=token,
    )


def send_password_reset_email(to_email: str, token: str) -> None:
    settings = get_settings()
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
    send_transactional_email(
        to_email=to_email,
        subject=f"Reset your {PRODUCT_NAME} password",
        body=(
            f"A password reset was requested for your {PRODUCT_NAME} account.\n\n"
            f"Open this link within 15 minutes to set a new password:\n"
            f"{reset_url}\n\n"
            "If you did not request a password reset, you can safely ignore this email."
        ),
        token_for_test_outbox=token,
    )
