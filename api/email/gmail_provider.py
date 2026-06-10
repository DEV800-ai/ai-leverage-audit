"""Gmail SMTP email provider.

Requires env vars:
  GMAIL_USER         — sender address (e.g. you@gmail.com)
  GMAIL_APP_PASSWORD — 16-char Google App Password (not your account password)

Gmail limits: ~500 emails/day for regular accounts, 2000/day for Workspace.
When you outgrow this, set NOTIFICATIONS_PROVIDER=resend and drop in a Resend
API key — the rest of the codebase is unchanged.
"""

from __future__ import annotations

import asyncio
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from api.email.provider import EmailProvider


class GmailProvider(EmailProvider):
    def __init__(self) -> None:
        self._user = os.environ["GMAIL_USER"]
        self._password = os.environ["GMAIL_APP_PASSWORD"]

    async def send(self, *, to: str, subject: str, html: str, text: str) -> None:
        await asyncio.get_event_loop().run_in_executor(
            None, self._send_sync, to, subject, html, text
        )

    def _send_sync(self, to: str, subject: str, html: str, text: str) -> None:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = self._user
        msg["To"] = to
        msg.attach(MIMEText(text, "plain"))
        msg.attach(MIMEText(html, "html"))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(self._user, self._password)
            smtp.sendmail(self._user, to, msg.as_string())
