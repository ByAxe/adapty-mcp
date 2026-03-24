"""Async client for the Adapty Server-Side API v2 and Analytics Export API."""

from __future__ import annotations

import json
import uuid
from typing import Any

import httpx


class AdaptyError(Exception):
    """Raised when the Adapty API returns an error response."""

    def __init__(self, status_code: int, error_code: str, details: str):
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(f"Adapty API {status_code} ({error_code}): {details}")


_COMMON_HEADERS = {
    "Content-Type": "application/json",
}


class AdaptyClient:
    """Async client for the Adapty Server-Side API v2 and Analytics Export API.

    Wraps all documented endpoints with typed methods.
    Authentication is handled via the secret API key in the Authorization header.
    """

    BASE_URL = "https://api.adapty.io"
    ANALYTICS_BASE_URL = "https://api-admin.adapty.io"

    def __init__(self, api_key: str):
        auth_headers = {
            **_COMMON_HEADERS,
            "Authorization": f"Api-Key {api_key}",
        }
        self._client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers=auth_headers,
            timeout=30.0,
        )
        self._analytics_client = httpx.AsyncClient(
            base_url=self.ANALYTICS_BASE_URL,
            headers=auth_headers,
            timeout=60.0,
        )

    # ── Internal helpers ──────────────────────────────────────

    @staticmethod
    def _profile_headers(
        profile_id: str | None = None,
        customer_user_id: str | None = None,
    ) -> dict[str, str]:
        headers: dict[str, str] = {}
        if profile_id:
            headers["adapty-profile-id"] = profile_id
        if customer_user_id:
            headers["adapty-customer-user-id"] = customer_user_id
        if not headers:
            raise ValueError("Either profile_id or customer_user_id is required")
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        response = await self._client.request(
            method,
            path,
            headers=headers,
            params=params,
            json=json_body,
        )

        if response.status_code == 204:
            return None

        if response.status_code >= 400:
            try:
                err = response.json()
                parts = []
                for entry in err.get("errors", []):
                    if isinstance(entry, str):
                        parts.append(entry)
                    elif isinstance(entry, dict):
                        source = entry.get("source", "")
                        msgs = entry.get("errors", [])
                        if isinstance(msgs, list):
                            parts.append(f"{source}: {', '.join(str(m) for m in msgs)}" if source else ", ".join(str(m) for m in msgs))
                        else:
                            parts.append(f"{source}: {msgs}" if source else str(msgs))
                    else:
                        parts.append(str(entry))
                details = "; ".join(parts) or response.text
                raise AdaptyError(
                    status_code=err.get("status_code", response.status_code),
                    error_code=err.get("error_code", "unknown"),
                    details=details,
                )
            except AdaptyError:
                raise
            except Exception:
                # Non-JSON response (e.g. HTML 404) — extract a clean message
                text = response.text.strip()
                if "<html" in text.lower():
                    text = f"HTTP {response.status_code} (non-JSON response from server)"
                raise AdaptyError(response.status_code, "unknown", text)

        if not response.text:
            return None
        return response.json()

    async def _analytics_request(
        self,
        path: str,
        json_body: dict[str, Any],
    ) -> dict[str, Any]:
        """Make a request to the Analytics Export API (different base URL)."""
        response = await self._analytics_client.request(
            "POST", path, json=json_body,
        )
        if response.status_code >= 400:
            try:
                err = response.json()
                parts = []
                for entry in err.get("errors", []):
                    if isinstance(entry, str):
                        parts.append(entry)
                    elif isinstance(entry, dict):
                        source = entry.get("source", "")
                        msgs = entry.get("errors", [])
                        if isinstance(msgs, list):
                            parts.append(f"{source}: {', '.join(str(m) for m in msgs)}" if source else ", ".join(str(m) for m in msgs))
                        else:
                            parts.append(f"{source}: {msgs}" if source else str(msgs))
                    else:
                        parts.append(str(entry))
                details = "; ".join(parts) or response.text
                raise AdaptyError(
                    status_code=err.get("status_code", response.status_code),
                    error_code=err.get("error_code", "unknown"),
                    details=details,
                )
            except AdaptyError:
                raise
            except Exception:
                text = response.text.strip()
                if "<html" in text.lower():
                    text = f"HTTP {response.status_code} (non-JSON response from server)"
                raise AdaptyError(response.status_code, "unknown", text)
        return response.json()

    # ── Paywalls ──────────────────────────────────────────────

    async def list_paywalls(self, page: int = 1, page_size: int = 20) -> dict:
        """List all paywalls. Paginated."""
        return await self._request(
            "GET",
            "/api/v2/server-side-api/paywalls/",
            params={"page[number]": page, "page[size]": page_size},
        )

    async def get_paywall(self, paywall_id: str) -> dict:
        """Get paywall details including products and remote config."""
        return await self._request(
            "GET",
            f"/api/v2/server-side-api/paywalls/{paywall_id}/",
        )

    async def update_paywall_remote_config(
        self,
        paywall_id: str,
        remote_configs: list[dict],
    ) -> dict:
        """Update paywall remote config. Overwrites all existing configs."""
        return await self._request(
            "PUT",
            f"/api/v2/server-side-api/paywalls/{paywall_id}/",
            json_body={"remote_configs": remote_configs},
        )

    # ── Profiles ──────────────────────────────────────────────

    async def get_profile(
        self,
        profile_id: str | None = None,
        customer_user_id: str | None = None,
    ) -> dict:
        """Get a user profile with subscriptions and access levels."""
        return await self._request(
            "GET",
            "/api/v2/server-side-api/profile/",
            headers=self._profile_headers(profile_id, customer_user_id),
        )

    async def create_profile(
        self,
        customer_user_id: str,
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
    ) -> dict:
        """Create a new user profile."""
        body: dict[str, Any] = {
            "installation_meta": {"device_id": str(uuid.uuid4())},
        }
        if first_name:
            body["first_name"] = first_name
        if last_name:
            body["last_name"] = last_name
        if email:
            body["email"] = email
        return await self._request(
            "POST",
            "/api/v2/server-side-api/profile/",
            headers=self._profile_headers(customer_user_id=customer_user_id),
            json_body=body,
        )

    async def update_profile(
        self,
        profile_id: str | None = None,
        customer_user_id: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        email: str | None = None,
        custom_attributes: list[dict] | None = None,
    ) -> dict:
        """Update profile attributes."""
        body: dict[str, Any] = {}
        if first_name is not None:
            body["first_name"] = first_name
        if last_name is not None:
            body["last_name"] = last_name
        if email is not None:
            body["email"] = email
        if custom_attributes is not None:
            body["custom_attributes"] = custom_attributes
        return await self._request(
            "PATCH",
            "/api/v2/server-side-api/profile/",
            headers=self._profile_headers(profile_id, customer_user_id),
            json_body=body,
        )

    async def delete_profile(
        self,
        profile_id: str | None = None,
        customer_user_id: str | None = None,
    ) -> None:
        """Delete a user profile. Irreversible."""
        await self._request(
            "DELETE",
            "/api/v2/server-side-api/profile/",
            headers=self._profile_headers(profile_id, customer_user_id),
        )

    # ── Access Levels ─────────────────────────────────────────

    async def grant_access_level(
        self,
        access_level_id: str,
        profile_id: str | None = None,
        customer_user_id: str | None = None,
        starts_at: str | None = None,
        expires_at: str | None = None,
    ) -> dict:
        """Grant an access level to a user."""
        body: dict[str, Any] = {"access_level_id": access_level_id}
        if starts_at:
            body["starts_at"] = starts_at
        if expires_at:
            body["expires_at"] = expires_at
        return await self._request(
            "POST",
            "/api/v2/server-side-api/purchase/profile/grant/access-level/",
            headers=self._profile_headers(profile_id, customer_user_id),
            json_body=body,
        )

    async def revoke_access_level(
        self,
        access_level_id: str,
        profile_id: str | None = None,
        customer_user_id: str | None = None,
    ) -> dict:
        """Revoke an access level from a user."""
        return await self._request(
            "POST",
            "/api/v2/server-side-api/purchase/profile/revoke/access-level/",
            headers=self._profile_headers(profile_id, customer_user_id),
            json_body={"access_level_id": access_level_id},
        )

    # ── Transactions ─────────────────────────────────────────

    async def set_transaction(
        self,
        profile_id: str | None = None,
        customer_user_id: str | None = None,
        *,
        purchase_type: str,
        store: str,
        store_product_id: str,
        store_transaction_id: str,
        store_original_transaction_id: str,
        price_country: str,
        price_currency: str,
        price_value: float,
        purchased_at: str,
        environment: str = "Production",
        # Subscription-only fields
        originally_purchased_at: str | None = None,
        expires_at: str | None = None,
        renew_status: bool | None = None,
    ) -> dict:
        """Record a transaction and grant access level."""
        body: dict[str, Any] = {
            "purchase_type": purchase_type,
            "store": store,
            "environment": environment,
            "store_product_id": store_product_id,
            "store_transaction_id": store_transaction_id,
            "store_original_transaction_id": store_original_transaction_id,
            "price": {
                "country": price_country,
                "currency": price_currency,
                "value": price_value,
            },
            "purchased_at": purchased_at,
        }
        if purchase_type == "subscription":
            if originally_purchased_at:
                body["originally_purchased_at"] = originally_purchased_at
            if expires_at:
                body["expires_at"] = expires_at
            if renew_status is not None:
                body["renew_status"] = renew_status
        return await self._request(
            "POST",
            "/api/v2/server-side-api/purchase/set/transaction/",
            headers=self._profile_headers(profile_id, customer_user_id),
            json_body=body,
        )

    # ── Analytics Export API ──────────────────────────────────

    async def get_analytics(
        self,
        chart_id: str,
        date_from: str,
        date_to: str,
        period_unit: str = "month",
        format: str = "json",
        **extra_filters: Any,
    ) -> dict:
        """Retrieve analytics data (revenue, MRR, subscriptions, etc.)."""
        filters: dict[str, Any] = {"date": [date_from, date_to]}
        filters.update(extra_filters)
        return await self._analytics_request(
            "/api/v1/client-api/metrics/analytics/",
            {
                "chart_id": chart_id,
                "filters": filters,
                "period_unit": period_unit,
                "format": format,
            },
        )

    async def get_cohort(
        self,
        date_from: str,
        date_to: str,
        period_unit: str = "month",
        value_field: str = "revenue",
        format: str = "json",
        **extra_filters: Any,
    ) -> dict:
        """Retrieve cohort analysis data."""
        filters: dict[str, Any] = {"date": [date_from, date_to]}
        filters.update(extra_filters)
        return await self._analytics_request(
            "/api/v1/client-api/metrics/cohort/",
            {
                "filters": filters,
                "period_unit": period_unit,
                "value_field": value_field,
                "format": format,
            },
        )

    async def get_conversion(
        self,
        date_from: str,
        date_to: str,
        from_period: int = 0,
        to_period: int = 1,
        period_unit: str = "month",
        format: str = "json",
        **extra_filters: Any,
    ) -> dict:
        """Retrieve conversion data. Periods are integers: 0=trial, 1=paid, 2=2nd renewal, etc."""
        filters: dict[str, Any] = {"date": [date_from, date_to]}
        filters.update(extra_filters)
        return await self._analytics_request(
            "/api/v1/client-api/metrics/conversion/",
            {
                "filters": filters,
                "from_period": from_period,
                "to_period": to_period,
                "period_unit": period_unit,
                "format": format,
            },
        )

    async def get_funnel(
        self,
        date_from: str,
        date_to: str,
        period_unit: str = "month",
        show_value_as: str = "both",
        format: str = "json",
        **extra_filters: Any,
    ) -> dict:
        """Retrieve funnel data."""
        filters: dict[str, Any] = {"date": [date_from, date_to]}
        filters.update(extra_filters)
        return await self._analytics_request(
            "/api/v1/client-api/metrics/funnel/",
            {
                "filters": filters,
                "period_unit": period_unit,
                "show_value_as": show_value_as,
                "format": format,
            },
        )

    async def get_ltv(
        self,
        date_from: str,
        date_to: str,
        period_unit: str = "month",
        period_type: str = "renewals",
        format: str = "json",
        **extra_filters: Any,
    ) -> dict:
        """Retrieve LTV (lifetime value) data."""
        filters: dict[str, Any] = {"date": [date_from, date_to]}
        filters.update(extra_filters)
        return await self._analytics_request(
            "/api/v1/client-api/metrics/ltv/",
            {
                "filters": filters,
                "period_unit": period_unit,
                "period_type": period_type,
                "format": format,
            },
        )

    async def get_retention(
        self,
        date_from: str,
        date_to: str,
        period_unit: str = "month",
        use_trial: bool = False,
        format: str = "json",
        **extra_filters: Any,
    ) -> dict:
        """Retrieve retention data."""
        filters: dict[str, Any] = {"date": [date_from, date_to]}
        filters.update(extra_filters)
        return await self._analytics_request(
            "/api/v1/client-api/metrics/retention/",
            {
                "filters": filters,
                "period_unit": period_unit,
                "use_trial": use_trial,
                "format": format,
            },
        )

    async def get_placements(
        self,
        placement_type: str = "paywall",
    ) -> dict:
        """Retrieve placement info with audiences and A/B tests."""
        return await self._analytics_request(
            "/api/v1/client-api/exports/placements/",
            {"filters": {"placement_type": placement_type}},
        )

    # ── Cleanup ───────────────────────────────────────────────

    async def close(self):
        await self._client.aclose()
        await self._analytics_client.aclose()
