from __future__ import annotations

"""Utility helpers for generating identifiers."""

import uuid


def generate_upload_id() -> str:
    """Return a short unique identifier for upload tasks."""
    return uuid.uuid4().hex[:12]


__all__ = ["generate_upload_id"]
