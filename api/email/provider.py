"""Abstract email provider — swap implementations without touching business logic."""

from __future__ import annotations

from abc import ABC, abstractmethod


class EmailProvider(ABC):
    @abstractmethod
    async def send(self, *, to: str, subject: str, html: str, text: str) -> None:
        """Send an email. Raises on failure."""
