"""Tests for Adapty Server-Side API v2 tools.

These tests run against the real Adapty API.
Set ADAPTY_SECRET_KEY env var to run them.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from adapty_mcp.client import AdaptyError

pytestmark = pytest.mark.asyncio(loop_scope="session")

# Known live paywall from the Adapty dashboard
LIVE_PAYWALL_ID = "c66aa3a5-7346-45b6-bc94-13c8b2bde141"


# ── Paywalls ──────────────────────────────────────────────────


class TestPaywalls:
    async def test_list_paywalls(self, client):
        result = await client.list_paywalls(page=1, page_size=10)
        assert "data" in result
        assert "meta" in result
        assert isinstance(result["data"], list)
        assert result["meta"]["pagination"]["page"] == 1

    async def test_list_paywalls_pagination(self, client):
        result = await client.list_paywalls(page=1, page_size=2)
        assert len(result["data"]) <= 2

    async def test_get_paywall(self, client):
        result = await client.get_paywall(LIVE_PAYWALL_ID)
        assert result["paywall_id"] == LIVE_PAYWALL_ID
        assert result["state"] == "live"
        assert "products" in result
        assert "remote_configs" in result

    async def test_get_paywall_not_found(self, client):
        fake_id = str(uuid.uuid4())
        with pytest.raises(AdaptyError) as exc_info:
            await client.get_paywall(fake_id)
        assert exc_info.value.status_code in (404, 500)

    async def test_update_paywall_remote_config_roundtrip(self, client):
        # Read current config
        pw = await client.get_paywall(LIVE_PAYWALL_ID)
        original = pw.get("remote_configs", [])

        # Write test config
        test_config = [{"locale": "en", "data": '{"_mcp_test": true}'}]
        updated = await client.update_paywall_remote_config(LIVE_PAYWALL_ID, test_config)
        assert len(updated.get("remote_configs", [])) >= 1

        # Restore
        restore = original if original else [{"locale": "en", "data": "{}"}]
        await client.update_paywall_remote_config(LIVE_PAYWALL_ID, restore)


# ── Profile lifecycle ─────────────────────────────────────────


class TestProfileLifecycle:
    """Tests create → read → update → grant → revoke → delete flow."""

    async def test_full_lifecycle(self, client):
        uid = f"mcp-pytest-{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc)

        # Create
        profile = await client.create_profile(
            customer_user_id=uid,
            first_name="Pytest",
            last_name="User",
            email="pytest@test.local",
        )
        data = profile["data"]
        assert data["customer_user_id"] == uid
        profile_id = data["profile_id"]

        try:
            # Read
            fetched = await client.get_profile(customer_user_id=uid)
            assert fetched["data"]["profile_id"] == profile_id

            # Update
            updated = await client.update_profile(
                customer_user_id=uid,
                first_name="Updated",
                custom_attributes=[{"key": "env", "value": "test"}],
            )
            attrs = updated["data"]["custom_attributes"]
            assert any(a["key"] == "env" and a["value"] == "test" for a in attrs)

            # Grant access
            granted = await client.grant_access_level(
                "premium",
                customer_user_id=uid,
                expires_at=(now + timedelta(hours=1)).isoformat(),
            )
            levels = granted["data"]["access_levels"]
            assert any(l["access_level_id"] == "premium" for l in levels)

            # Revoke access
            revoked = await client.revoke_access_level("premium", customer_user_id=uid)
            levels = revoked["data"]["access_levels"]
            premium = next(l for l in levels if l["access_level_id"] == "premium")
            assert premium["cancellation_reason"] == "adapty_revoked"

        finally:
            # Delete (always clean up)
            await client.delete_profile(customer_user_id=uid)

        # Verify deletion
        with pytest.raises(AdaptyError) as exc_info:
            await client.get_profile(customer_user_id=uid)
        assert exc_info.value.status_code == 404


# ── Transactions ──────────────────────────────────────────────


class TestTransactions:
    async def test_set_subscription_transaction(self, client):
        uid = f"mcp-pytest-txn-{uuid.uuid4().hex[:8]}"
        now = datetime.now(timezone.utc)
        await client.create_profile(customer_user_id=uid)

        try:
            result = await client.set_transaction(
                customer_user_id=uid,
                purchase_type="subscription",
                store="app_store",
                store_product_id="com.test.monthly",
                store_transaction_id=str(uuid.uuid4()),
                store_original_transaction_id=str(uuid.uuid4()),
                price_country="US",
                price_currency="USD",
                price_value=9.99,
                purchased_at=now.isoformat(),
                environment="Sandbox",
                originally_purchased_at=now.isoformat(),
                expires_at=(now + timedelta(days=30)).isoformat(),
                renew_status=True,
            )
            data = result["data"]
            assert len(data["subscriptions"]) >= 1
            assert len(data["access_levels"]) >= 1
        finally:
            await client.delete_profile(customer_user_id=uid)


# ── Error handling ────────────────────────────────────────────


class TestErrorHandling:
    async def test_profile_not_found(self, client):
        with pytest.raises(AdaptyError) as exc_info:
            await client.get_profile(customer_user_id="definitely-nonexistent-xyz")
        assert exc_info.value.status_code == 404
        assert exc_info.value.error_code == "profile_does_not_exist"

    async def test_missing_identifier_raises_value_error(self, client):
        with pytest.raises(ValueError, match="Either profile_id or customer_user_id"):
            await client.get_profile()

    async def test_invalid_access_level(self, client):
        uid = f"mcp-pytest-err-{uuid.uuid4().hex[:8]}"
        await client.create_profile(customer_user_id=uid)
        try:
            with pytest.raises(AdaptyError) as exc_info:
                await client.grant_access_level("nonexistent_level", customer_user_id=uid)
            assert exc_info.value.status_code == 400
        finally:
            await client.delete_profile(customer_user_id=uid)
