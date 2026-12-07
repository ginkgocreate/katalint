"""Background worker jobs.

Anything that would block the checkout request path belongs here.
"""

from __future__ import annotations

from typing import Any


def enqueue_receipt_email(order: dict[str, Any]) -> dict[str, Any]:
    """Queue a receipt email. Stub: returns the job payload."""
    return {"job": "receipt_email", "total": str(order["total"])}
