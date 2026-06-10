"""Email provider factory.

NOTIFICATIONS_PROVIDER=gmail  (default) → GmailProvider
NOTIFICATIONS_PROVIDER=resend           → ResendProvider
"""

from __future__ import annotations

import os

from api.email.provider import EmailProvider


def build_email_provider() -> EmailProvider:
    choice = os.environ.get("NOTIFICATIONS_PROVIDER", "gmail").lower()
    if choice == "gmail":
        from api.email.gmail_provider import GmailProvider
        return GmailProvider()
    if choice == "resend":
        from api.email.resend_provider import ResendProvider
        return ResendProvider()
    raise ValueError(f"Unknown NOTIFICATIONS_PROVIDER={choice!r}. Use 'gmail' or 'resend'.")
