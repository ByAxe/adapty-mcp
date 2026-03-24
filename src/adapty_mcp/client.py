"""Async client for the Adapty Server-Side API v2."""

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


class AdaptyClient:
    """Async client for the Adapty Server-Side API v2.

    Wraps all documented endpoints with typed methods.
    Authentication is handled via the secret API key in the Authorization header.
    """

    BASE_URL = "https://api.adapty.io"

    def __init__(self, api_key: str):
        self._client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Api-Key {api_key}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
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
                    source = entry.get("source", "")
                    msgs = entry.get("errors", [])
                    parts.append(f"{source}: {', '.join(msgs)}" if source else ", ".join(msgs))
                details = "; ".join(parts) or response.text
                raise AdaptyError(
                    status_code=err.get("status_code", response.status_code),
                    error_code=err.get("error_code", "unknown"),
                    details=details,
                )
            except (json.JSONDecodeError, KeyError):
                raise AdaptyError(response.status_code, "unknown", response.text)

        if not response.text:
            return None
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

    # ── Cleanup ───────────────────────────────────────────────

    async def close(self):
        await self._client.aclose()
