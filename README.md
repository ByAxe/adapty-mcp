# adapty-mcp

MCP server for [Adapty](https://adapty.io) — manage paywalls, user profiles, subscriptions, access levels, and analytics directly from Claude Code, Codex, or any MCP-compatible client.

## Features

### Paywall Management

| Tool | Description |
|------|-------------|
| `list_paywalls` | List all paywalls with states, products, and pagination |
| `get_paywall` | Get paywall details including remote config and products |
| `update_paywall_remote_config` | Update paywall text, styling, and feature flags |

### Profile Management

| Tool | Description |
|------|-------------|
| `get_profile` | Look up user subscription status, access levels, purchases |
| `create_profile` | Create a new user profile |
| `update_profile` | Update profile attributes and custom attributes |
| `delete_profile` | Delete a user profile (irreversible) |

### Access & Transactions

| Tool | Description |
|------|-------------|
| `grant_access_level` | Grant an access level to a user |
| `revoke_access_level` | Revoke an access level from a user |
| `set_transaction` | Record a purchase (subscription or one-time) for testing |

### Analytics (Export API)

| Tool | Description |
|------|-------------|
| `get_analytics` | Revenue, MRR, ARR, ARPPU, subscriptions, trials, installs |
| `get_cohort` | Cohort retention analysis by install date |
| `get_conversion` | Trial-to-paid, paid-to-renewal conversion rates |
| `get_funnel` | Install → paywall → trial → subscription funnel |
| `get_ltv` | Lifetime value by segment (revenue, proceeds, net) |
| `get_retention` | Subscription retention over time |
| `get_placements` | Placement → paywall → audience mapping |

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- Adapty **Secret API key** (from [Adapty Dashboard](https://app.adapty.io) -> App Settings -> General -> API keys)

## Installation

### Claude Code

Add to your `~/.claude.json` (global) or project `.claude/settings.json`:

```json
{
  "mcpServers": {
    "adapty": {
      "type": "stdio",
      "command": "uv",
      "args": [
        "--directory",
        "/path/to/adapty-mcp",
        "run",
        "adapty-mcp"
      ],
      "env": {
        "ADAPTY_SECRET_KEY": "secret_live_YOUR_KEY_HERE"
      }
    }
  }
}
```

### Codex CLI

Add to your `~/.codex/config.toml`:

```toml
[mcp_servers.adapty]
args = ["--directory", "/path/to/adapty-mcp", "run", "adapty-mcp"]
command = "uv"
enabled = true

[mcp_servers.adapty.env]
ADAPTY_SECRET_KEY = "secret_live_YOUR_KEY_HERE"
```

### From source

```bash
git clone https://github.com/ByAxe/adapty-mcp.git
cd adapty-mcp
uv sync
```

## Usage examples

Once configured, the tools are available in Claude Code:

**List paywalls:**
> "Show me all paywalls in Adapty"

**Check a user's subscription:**
> "Look up the Adapty profile for user ID abc123"

**Grant test access:**
> "Grant premium access to user test@example.com for 30 days"

**Update paywall content:**
> "Change the title on the main paywall to 'Unlock Premium'"

**Revenue this quarter:**
> "Show me revenue analytics for Q1 2026"

**Placement mapping:**
> "Which paywalls are assigned to which placements?"

## Testing

Run the test suite against the real Adapty API:

```bash
ADAPTY_SECRET_KEY="secret_live_YOUR_KEY" uv run pytest tests/ -v
```

Tests cover all 17 tools including:
- CRUD operations on profiles (create → read → update → grant → revoke → delete)
- Paywall listing and remote config round-trips
- Transaction recording
- All 7 analytics endpoints
- Error handling (404s, validation, malformed input)

## API coverage

This server wraps both the [Server-Side API v2](https://adapty.io/docs/getting-started-with-server-side-api) (`api.adapty.io`) and the [Analytics Export API](https://adapty.io/docs/export-analytics-api) (`api-admin.adapty.io`):

- **Paywalls**: list, get details, update remote config
- **Profiles**: create, read, update, delete
- **Access Levels**: grant, revoke
- **Transactions**: record subscription and one-time purchases
- **Analytics**: revenue, cohort, conversion, funnel, LTV, retention
- **Placements**: read placement → paywall → audience mapping

### Not covered (requires Adapty Dashboard)

- Creating new paywalls
- Adding/removing products from paywalls
- Managing placements and A/B tests
- Audience and segment management

## Configuration

| Environment Variable | Required | Description |
|---------------------|----------|-------------|
| `ADAPTY_SECRET_KEY` | Yes | Your Adapty secret API key (`secret_live_...`) |

## License

MIT
