# zomato-mcp-server (Python)

Python equivalent of the Zomato MCP server — built with FastMCP and Pydantic v2.

## Project Structure

```
zomato-mcp-python/
├── server.py                  # Entry point — all MCP tool registrations
├── requirements.txt           # Python dependencies
├── src/
│   ├── __init__.py
│   ├── types.py               # Pydantic models (data shapes + input validation)
│   ├── constants.py           # Shared constants (TAX_RATE, PAYMENT_METHODS, etc.)
│   └── zomato_service.py      # Business logic + mock data + session state
└── README.md
```

## Tools Exposed

| Tool | Description |
|------|-------------|
| `zomato_search_restaurants` | Search by name, cuisine, rating, delivery time |
| `zomato_get_menu` | Fetch full menu for a restaurant |
| `zomato_add_to_cart` | Add an item to the cart |
| `zomato_remove_from_cart` | Remove an item from the cart |
| `zomato_view_cart` | View cart with totals |
| `zomato_clear_cart` | Empty the cart |
| `zomato_set_delivery_address` | Set delivery address |
| `zomato_place_order` | Place order (UPI / Card / COD / Zomato Pay) |
| `zomato_track_order` | Track order status |
| `zomato_list_orders` | List all session orders |

## Setup

### 1. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # Mac/Linux
# venv\Scripts\activate         # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run

**stdio mode** (Claude Desktop / Claude Code):
```bash
python server.py
```

**HTTP mode** (curl / remote clients):
```bash
TRANSPORT=http PORT=3000 python server.py
```

## Test with curl (HTTP mode)

```bash
# Search restaurants
curl -X POST http://localhost:3000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{
    "jsonrpc": "2.0", "id": 1,
    "method": "tools/call",
    "params": {
      "name": "zomato_search_restaurants",
      "arguments": {"query": "biryani"}
    }
  }'

# List all tools
curl -X POST http://localhost:3000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

# Automated Python client

Use `mcp_client.py` to auto-generate or reuse an MCP session ID and call tools safely.

```bash
./venv/bin/python mcp_client.py initialize

./venv/bin/python mcp_client.py tool zomato_search_restaurants \
  --arguments '{"query": "burgers"}'
```

## Connect to Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (Mac):

```json
{
  "mcpServers": {
    "zomato": {
      "command": "python",
      "args": ["/absolute/path/to/zomato-mcp-python/server.py"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/zomato-mcp-python"
      }
    }
  }
}
```

## Connect to Claude Code (VS Code)

```bash
claude mcp add zomato python /absolute/path/to/zomato-mcp-python/server.py
```

## Python vs TypeScript — Key Differences

| Aspect | TypeScript | Python |
|--------|-----------|--------|
| Framework | `@modelcontextprotocol/sdk` + Express | `FastMCP` (higher-level) |
| Validation | Zod schemas | Pydantic v2 models |
| Tool registration | `server.registerTool(name, config, handler)` | `@mcp.tool()` decorator |
| Descriptions | Written manually in `description` field | Auto-extracted from docstrings |
| HTTP transport | Express + StreamableHTTPServerTransport | Built into FastMCP |
| Build step | `npm run build` (TypeScript → JavaScript) | None — runs directly |
| Types | Compile-time (TypeScript) | Runtime (Pydantic) |
