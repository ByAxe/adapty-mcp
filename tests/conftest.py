"""Shared fixtures for Adapty MCP tests."""

from __future__ import annotations

import os

import pytest
import pytest_asyncio

from adapty_mcp.client import AdaptyClient


def _get_api_key() -> str:
    key = os.environ.get("ADAPTY_SECRET_KEY")
    if not key:
        pytest.skip("ADAPTY_SECRET_KEY not set — skipping live API tests")
    return key


@pytest_asyncio.fixture
async def client():
    """Provide an authenticated AdaptyClient, closed after the test."""
    c = AdaptyClient(_get_api_key())
    yield c
    await c.close()
