"""Shared pytest setup."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _no_real_ai(monkeypatch):
    """Keep tests offline even when a developer's ``.env`` holds a real Gemini key.

    Tests switch AI on only with fake providers or explicit env vars; reading
    ``.env`` would otherwise turn ``AI_PROVIDER=gemini`` back on and make real,
    slow and paid requests.
    """
    monkeypatch.setattr("app.ai.config._load_dotenv", lambda: None)
    monkeypatch.setenv("AI_PROVIDER", "none")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
