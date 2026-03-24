# adapty-mcp

MCP server for [Adapty](https://adapty.io) — manage paywalls, user profiles, subscriptions, and access levels directly from Claude Code or any MCP-compatible client.

## Features

| Tool | Description |
|------|-------------|
| `list_paywalls` | List all paywalls with states, products, and pagination |
| `get_paywall` | Get paywall details including remote config and products |
| `update_paywall_remote_config` | Update paywall text, styling, and feature flags |
| `get_profile` | Look up user subscription status, access levels, purchases |
| `create_profile` | Create a new user profile |
| `update_profile` | Update profile attributes and custom attributes |
| `delete_profile` | Delete a user profile (irreversible) |
| `grant_access_level` | Grant an access level to a user |
| `revoke_access_level` | Revoke an access level from a user |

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

### From source

```bash
git clone https://github.com/ByAxe/adapty-mcp.git
cd adapty-mcp
uv sync
```

### With pip

```bash
pip install -e /path/to/adapty-mcp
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

## API coverage

This server wraps the [Adapty Server-Side API v2](https://adapty.io/docs/getting-started-with-server-side-api):

- **Paywalls**: list, get details, update remote config
- **Profiles**: create, read, update, delete
- **Access Levels**: grant, revoke

### Not covered (requires Adapty Dashboard)

- Creating new paywalls
- Adding/removing products from paywalls
- Managing placements and A/B tests
- Analytics export (planned)

## Configuration

| Environment Variable | Required | Description |
|---------------------|----------|-------------|
| `ADAPTY_SECRET_KEY` | Yes | Your Adapty secret API key (`secret_live_...`) |

## License

MIT
