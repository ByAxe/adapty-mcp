"""Tests for Adapty Analytics Export API tools.

These tests run against the real Adapty Analytics API (api-admin.adapty.io).
Set ADAPTY_SECRET_KEY env var to run them.
"""

from __future__ import annotations

import pytest

from adapty_mcp.client import AdaptyError

pytestmark = pytest.mark.asyncio(loop_scope="session")

# Date range covering recent data
DATE_FROM = "2026-01-01"
DATE_TO = "2026-03-24"


class TestAnalytics:
    async def test_get_analytics_revenue(self, client):
        result = await client.get_analytics("revenue", DATE_FROM, DATE_TO)
        assert "data" in result

    async def test_get_analytics_subscriptions_active(self, client):
        result = await client.get_analytics("subscriptions_active", DATE_FROM, DATE_TO)
        assert "data" in result

    async def test_get_analytics_installs(self, client):
        result = await client.get_analytics("installs", DATE_FROM, DATE_TO)
        assert "data" in result

    async def test_get_analytics_mrr(self, client):
        result = await client.get_analytics("mrr", DATE_FROM, DATE_TO)
        assert "data" in result

    async def test_get_analytics_with_period_unit(self, client):
        result = await client.get_analytics(
            "revenue", DATE_FROM, DATE_TO, period_unit="week"
        )
        assert "data" in result


class TestCohort:
    async def test_get_cohort_default(self, client):
        result = await client.get_cohort(DATE_FROM, DATE_TO)
        assert "data" in result

    async def test_get_cohort_subscribers(self, client):
        result = await client.get_cohort(
            DATE_FROM, DATE_TO, value_field="subscribers"
        )
        assert "data" in result


class TestConversion:
    async def test_trial_to_paid(self, client):
        result = await client.get_conversion(
            DATE_FROM, DATE_TO, from_period=0, to_period=1
        )
        assert "value" in result
        assert result["title"] == "Conversion rate from trial to paid"

    async def test_paid_to_renewal(self, client):
        result = await client.get_conversion(
            DATE_FROM, DATE_TO, from_period=1, to_period=2
        )
        assert "value" in result


class TestFunnel:
    async def test_get_funnel(self, client):
        result = await client.get_funnel(DATE_FROM, DATE_TO)
        assert "data" in result


class TestLTV:
    async def test_get_ltv(self, client):
        result = await client.get_ltv(DATE_FROM, DATE_TO)
        assert "revenue" in result
        assert "proceeds" in result
        assert "net_revenue" in result


class TestRetention:
    async def test_get_retention(self, client):
        result = await client.get_retention(DATE_FROM, DATE_TO)
        assert "data" in result

    async def test_get_retention_with_trial(self, client):
        result = await client.get_retention(DATE_FROM, DATE_TO, use_trial=True)
        assert "data" in result


class TestPlacements:
    async def test_get_placements_paywall(self, client):
        result = await client.get_placements("paywall")
        assert "paywall_placements" in result
        placements = result["paywall_placements"]
        assert isinstance(placements, list)
        # Verify known placement exists
        dev_ids = [p["developer_id"] for p in placements]
        assert "main_paywall_view" in dev_ids

    async def test_placement_has_expected_fields(self, client):
        result = await client.get_placements("paywall")
        for p in result["paywall_placements"]:
            assert "developer_id" in p
            assert "placement_name" in p
            assert "audience_name" in p
            assert "paywall_name" in p
