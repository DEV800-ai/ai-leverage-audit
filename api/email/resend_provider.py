"""Resend email provider — drop-in replacement for Gmail at scale.

To activate: set NOTIFICATIONS_PROVIDER=resend and RESEND_API_KEY=re_...
Install: add 'resend>=2' to pyproject.toml dependencies.
"""

from __future__ import annotations

import os

from api.email.provider import EmailProvider


class ResendProvider(EmailProvider):
    def __init__(self) -> None:
        try:
            import resend  # noqa: F401
        except ImportError as e:
            raise ImportError(
                "resend package is not installed. Add 'resend>=2' to pyproject.toml."
            ) from e
        self._api_key = os.environ["RESEND_API_KEY"]

    async def send(self, *, to: str, subject: str, html: str, text: str) -> None:
        import resend
        resend.api_key = self._api_key
        resend.Emails.send({
            "from": os.environ.get("RESEND_FROM", "noreply@yourdomain.com"),
            "to": to,
            "subject": subject,
            "html": html,
            "text": text,
        })
