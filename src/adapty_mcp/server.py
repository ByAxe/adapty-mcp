"""MCP server for Adapty subscription management.

Exposes tools for managing paywalls, user profiles, and access levels
via the Adapty Server-Side API v2.
"""

from __future__ import annotations

import json
import os

from mcp.server.fastmcp import FastMCP

from adapty_mcp.client import AdaptyClient, AdaptyError

mcp = FastMCP(
    "adapty",
    instructions=(
        "Adapty subscription management server. "
        "Use these tools to inspect paywalls, look up user profiles and subscriptions, "
        "grant or revoke access levels, and update paywall remote configs. "
        "Profile identification requires either an Adapty profile_id (UUID) "
        "or a customer_user_id (your app's user ID)."
    ),
)

_client: AdaptyClient | None = None


def _get_client() -> AdaptyClient:
    global _client
    if _client is None:
        key = os.environ.get("ADAPTY_SECRET_KEY")
        if not key:
            raise RuntimeError(
                "ADAPTY_SECRET_KEY environment variable is not set. "
                "Configure it in your MCP server settings."
            )
        _client = AdaptyClient(key)
    return _client


def _fmt(data: dict | list | None) -> str:
    """Format API response as readable JSON."""
    if data is None:
        return "OK (no content)"
    return json.dumps(data, indent=2, ensure_ascii=False)


# ── Paywall Tools ─────────────────────────────────────────────


@mcp.tool()
async def list_paywalls(page: int = 1, page_size: int = 20) -> str:
    """List all paywalls configured in Adapty.

    Returns paywall titles, IDs, states (draft/live/inactive/archived),
    attached products, and pagination info. Use this to discover what
    paywalls exist and their current state.

    Args:
        page: Page number (starts at 1).
        page_size: Items per page (1-100, default 20).
    """
    try:
        result = await _get_client().list_paywalls(page, page_size)
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def get_paywall(paywall_id: str) -> str:
    """Get detailed information about a specific paywall.

    Returns the paywall's title, state, attached products, remote config
    (locale-specific content and styling), and screenshot URL.

    The remote_configs array contains the paywall's customizable content:
    each entry has a "locale" and a "data" field (JSON string) that controls
    titles, descriptions, button text, colors, etc.

    Args:
        paywall_id: The UUID of the paywall (from list_paywalls).
    """
    try:
        result = await _get_client().get_paywall(paywall_id)
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def update_paywall_remote_config(
    paywall_id: str,
    remote_configs_json: str,
) -> str:
    """Update a paywall's remote config (text, styling, feature flags).

    IMPORTANT: This OVERWRITES all existing remote configs for the paywall.
    To preserve existing configs, first call get_paywall to read the current
    remote_configs, modify what you need, then pass the complete array here.

    Args:
        paywall_id: The UUID of the paywall to update.
        remote_configs_json: JSON string — an array of config objects.
            Each object: {"locale": "en", "data": "<JSON string of config>"}
            Example: [{"locale": "en", "data": "{\"title\": \"Go Premium\"}"}]
    """
    try:
        configs = json.loads(remote_configs_json)
        if not isinstance(configs, list):
            return "Error: remote_configs_json must be a JSON array"
        result = await _get_client().update_paywall_remote_config(paywall_id, configs)
        return _fmt(result)
    except json.JSONDecodeError as e:
        return f"Error: invalid JSON in remote_configs_json: {e}"
    except AdaptyError as e:
        return f"Error: {e}"


# ── Profile Tools ─────────────────────────────────────────────


@mcp.tool()
async def get_profile(
    profile_id: str = "",
    customer_user_id: str = "",
) -> str:
    """Look up a user's Adapty profile.

    Returns the user's subscription status, active access levels,
    purchase history, revenue, and custom attributes.
    Use this to debug subscription issues or verify a user's access.

    Args:
        profile_id: Adapty's internal profile UUID.
        customer_user_id: Your app's user ID (e.g. Firebase UID).
    Provide at least one.
    """
    try:
        result = await _get_client().get_profile(
            profile_id=profile_id or None,
            customer_user_id=customer_user_id or None,
        )
        return _fmt(result)
    except (AdaptyError, ValueError) as e:
        return f"Error: {e}"


@mcp.tool()
async def create_profile(
    customer_user_id: str,
    first_name: str = "",
    last_name: str = "",
    email: str = "",
) -> str:
    """Create a new user profile in Adapty.

    Use this to register a user before granting access levels or
    recording transactions.

    Args:
        customer_user_id: Your app's user ID for this profile.
        first_name: Optional first name.
        last_name: Optional last name.
        email: Optional email address.
    """
    try:
        result = await _get_client().create_profile(
            customer_user_id=customer_user_id,
            first_name=first_name or None,
            last_name=last_name or None,
            email=email or None,
        )
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def update_profile(
    profile_id: str = "",
    customer_user_id: str = "",
    first_name: str = "",
    last_name: str = "",
    email: str = "",
    custom_attributes_json: str = "",
) -> str:
    """Update a user profile's attributes.

    Args:
        profile_id: Adapty's internal profile UUID.
        customer_user_id: Your app's user ID.
        first_name: New first name (empty = no change).
        last_name: New last name (empty = no change).
        email: New email (empty = no change).
        custom_attributes_json: JSON array of {"key": "...", "value": "..."} objects.
    Provide at least one of profile_id or customer_user_id.
    """
    try:
        custom_attrs = None
        if custom_attributes_json:
            custom_attrs = json.loads(custom_attributes_json)
        result = await _get_client().update_profile(
            profile_id=profile_id or None,
            customer_user_id=customer_user_id or None,
            first_name=first_name or None,
            last_name=last_name or None,
            email=email or None,
            custom_attributes=custom_attrs,
        )
        return _fmt(result)
    except json.JSONDecodeError as e:
        return f"Error: invalid JSON in custom_attributes_json: {e}"
    except (AdaptyError, ValueError) as e:
        return f"Error: {e}"


@mcp.tool()
async def delete_profile(
    profile_id: str = "",
    customer_user_id: str = "",
) -> str:
    """Delete a user profile from Adapty. This action is IRREVERSIBLE.

    Args:
        profile_id: Adapty's internal profile UUID.
        customer_user_id: Your app's user ID.
    Provide at least one.
    """
    try:
        await _get_client().delete_profile(
            profile_id=profile_id or None,
            customer_user_id=customer_user_id or None,
        )
        return "Profile deleted successfully."
    except (AdaptyError, ValueError) as e:
        return f"Error: {e}"


# ── Access Level Tools ────────────────────────────────────────


@mcp.tool()
async def grant_access_level(
    access_level_id: str,
    profile_id: str = "",
    customer_user_id: str = "",
    starts_at: str = "",
    expires_at: str = "",
) -> str:
    """Grant an access level to a user.

    Use this for testing, manual overrides, or granting complimentary access.
    Common access level examples: "premium", "pro", "chat_premium".

    Args:
        access_level_id: Access level to grant (matches your Adapty dashboard config).
        profile_id: Adapty's internal profile UUID.
        customer_user_id: Your app's user ID.
        starts_at: ISO 8601 datetime when access starts (default: now).
        expires_at: ISO 8601 datetime when access expires (omit for lifetime access).
    Provide at least one of profile_id or customer_user_id.
    """
    try:
        result = await _get_client().grant_access_level(
            access_level_id=access_level_id,
            profile_id=profile_id or None,
            customer_user_id=customer_user_id or None,
            starts_at=starts_at or None,
            expires_at=expires_at or None,
        )
        return _fmt(result)
    except (AdaptyError, ValueError) as e:
        return f"Error: {e}"


@mcp.tool()
async def revoke_access_level(
    access_level_id: str,
    profile_id: str = "",
    customer_user_id: str = "",
) -> str:
    """Revoke an access level from a user.

    Args:
        access_level_id: Access level to revoke (e.g. "premium", "chat_premium").
        profile_id: Adapty's internal profile UUID.
        customer_user_id: Your app's user ID.
    Provide at least one of profile_id or customer_user_id.
    """
    try:
        result = await _get_client().revoke_access_level(
            access_level_id=access_level_id,
            profile_id=profile_id or None,
            customer_user_id=customer_user_id or None,
        )
        return _fmt(result)
    except (AdaptyError, ValueError) as e:
        return f"Error: {e}"


# ── Transaction Tools ─────────────────────────────────────────


@mcp.tool()
async def set_transaction(
    store_product_id: str,
    price_value: float,
    price_currency: str,
    price_country: str,
    profile_id: str = "",
    customer_user_id: str = "",
    purchase_type: str = "subscription",
    store: str = "app_store",
    environment: str = "Sandbox",
    purchased_at: str = "",
    store_transaction_id: str = "",
    store_original_transaction_id: str = "",
    originally_purchased_at: str = "",
    expires_at: str = "",
    renew_status: bool = True,
) -> str:
    """Record a transaction for a user, granting the associated access level.

    Use this to simulate purchases for testing. For subscriptions, provide
    originally_purchased_at, expires_at, and renew_status.

    Args:
        store_product_id: Product ID from your app store (e.g. "com.app.monthly").
        price_value: Price amount (e.g. 9.99).
        price_currency: Currency code (e.g. "USD").
        price_country: Country code (e.g. "US").
        profile_id: Adapty profile UUID.
        customer_user_id: Your app's user ID.
        purchase_type: "subscription" or "one_time_purchase".
        store: "app_store", "play_store", or "stripe".
        environment: "Production" or "Sandbox".
        purchased_at: ISO 8601 datetime (default: now).
        store_transaction_id: Transaction ID from store (auto-generated if empty).
        store_original_transaction_id: Original transaction ID (auto-generated if empty).
        originally_purchased_at: ISO 8601 datetime of first purchase (subscriptions).
        expires_at: ISO 8601 datetime when subscription expires.
        renew_status: Whether subscription will auto-renew.
    """
    import uuid
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()
    txn_id = store_transaction_id or str(uuid.uuid4())

    try:
        result = await _get_client().set_transaction(
            profile_id=profile_id or None,
            customer_user_id=customer_user_id or None,
            purchase_type=purchase_type,
            store=store,
            store_product_id=store_product_id,
            store_transaction_id=txn_id,
            store_original_transaction_id=store_original_transaction_id or txn_id,
            price_country=price_country,
            price_currency=price_currency,
            price_value=price_value,
            purchased_at=purchased_at or now,
            environment=environment,
            originally_purchased_at=originally_purchased_at or (purchased_at or now),
            expires_at=expires_at or None,
            renew_status=renew_status if purchase_type == "subscription" else None,
        )
        return _fmt(result)
    except (AdaptyError, ValueError) as e:
        return f"Error: {e}"


# ── Analytics Tools ───────────────────────────────────────────


@mcp.tool()
async def get_analytics(
    chart_id: str,
    date_from: str,
    date_to: str,
    period_unit: str = "month",
) -> str:
    """Retrieve analytics metrics over a date range.

    Available chart_id values:
      revenue, mrr, arr, arppu, arpu, installs,
      subscriptions_active, subscriptions_new,
      subscriptions_renewal_cancelled, subscriptions_expired,
      trials_active, trials_new, trials_renewal_cancelled, trials_expired,
      grace_period, billing_issue, refund_events, refund_money,
      non_subscriptions

    Args:
        chart_id: The metric to retrieve (see list above).
        date_from: Start date (YYYY-MM-DD).
        date_to: End date (YYYY-MM-DD).
        period_unit: Granularity — "day", "week", "month", "quarter", or "year".
    """
    try:
        result = await _get_client().get_analytics(
            chart_id=chart_id,
            date_from=date_from,
            date_to=date_to,
            period_unit=period_unit,
        )
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def get_cohort(
    date_from: str,
    date_to: str,
    period_unit: str = "month",
    value_field: str = "revenue",
) -> str:
    """Retrieve cohort analysis data.

    Shows how user cohorts (grouped by install date) behave over time
    in terms of revenue, subscriptions, or other metrics.

    Args:
        date_from: Start date (YYYY-MM-DD).
        date_to: End date (YYYY-MM-DD).
        period_unit: Granularity — "day", "week", "month", "quarter", or "year".
        value_field: Metric — "revenue", "arppu", "arpu", "arpas", "subscribers", "subscriptions".
    """
    try:
        result = await _get_client().get_cohort(
            date_from=date_from,
            date_to=date_to,
            period_unit=period_unit,
            value_field=value_field,
        )
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def get_conversion(
    date_from: str,
    date_to: str,
    from_period: int = 0,
    to_period: int = 1,
    period_unit: str = "month",
) -> str:
    """Retrieve conversion rate data between subscription stages.

    Period values (integers):
      0 = trial, 1 = first paid period, 2 = second renewal, etc.
    Common queries:
      from_period=0, to_period=1 → trial-to-paid conversion
      from_period=1, to_period=2 → paid-to-renewal conversion

    Args:
        date_from: Start date (YYYY-MM-DD).
        date_to: End date (YYYY-MM-DD).
        from_period: Source stage (0=trial, 1=paid, 2=2nd renewal, ...).
        to_period: Target stage (must be > from_period).
        period_unit: Granularity — "day", "week", "month", "quarter", or "year".
    """
    try:
        result = await _get_client().get_conversion(
            date_from=date_from,
            date_to=date_to,
            from_period=from_period,
            to_period=to_period,
            period_unit=period_unit,
        )
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def get_funnel(
    date_from: str,
    date_to: str,
    period_unit: str = "month",
) -> str:
    """Retrieve funnel data showing user progression through subscription stages.

    Shows Install → Paywall → Trial → Subscription with drop-off rates.

    Args:
        date_from: Start date (YYYY-MM-DD).
        date_to: End date (YYYY-MM-DD).
        period_unit: Granularity — "day", "week", "month", "quarter", or "year".
    """
    try:
        result = await _get_client().get_funnel(
            date_from=date_from,
            date_to=date_to,
            period_unit=period_unit,
        )
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def get_ltv(
    date_from: str,
    date_to: str,
    period_unit: str = "month",
    period_type: str = "renewals",
) -> str:
    """Retrieve Lifetime Value (LTV) data.

    Shows revenue, proceeds, and net revenue per user over time.

    Args:
        date_from: Start date (YYYY-MM-DD).
        date_to: End date (YYYY-MM-DD).
        period_unit: Granularity — "day", "week", "month", "quarter", or "year".
        period_type: "renewals" or "days".
    """
    try:
        result = await _get_client().get_ltv(
            date_from=date_from,
            date_to=date_to,
            period_unit=period_unit,
            period_type=period_type,
        )
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def get_retention(
    date_from: str,
    date_to: str,
    period_unit: str = "month",
    use_trial: bool = False,
) -> str:
    """Retrieve retention data showing how users stay subscribed over time.

    Args:
        date_from: Start date (YYYY-MM-DD).
        date_to: End date (YYYY-MM-DD).
        period_unit: Granularity — "day", "week", "month", "quarter", or "year".
        use_trial: Include trial periods in retention calculation.
    """
    try:
        result = await _get_client().get_retention(
            date_from=date_from,
            date_to=date_to,
            period_unit=period_unit,
            use_trial=use_trial,
        )
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


@mcp.tool()
async def get_placements(
    placement_type: str = "paywall",
) -> str:
    """Retrieve placement configuration showing which paywalls are assigned where.

    Returns placement IDs, names, audiences, A/B tests, and associated paywalls.
    This is the mapping between your app's hardcoded placement IDs and
    the paywalls/audiences configured in the Adapty dashboard.

    Args:
        placement_type: "paywall" or "onboarding".
    """
    try:
        result = await _get_client().get_placements(
            placement_type=placement_type,
        )
        return _fmt(result)
    except AdaptyError as e:
        return f"Error: {e}"


def main():
    mcp.run()


if __name__ == "__main__":
    main()
