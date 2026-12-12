# Data Explorer MCP server

An MCP server that lets an agent look up country data over STDIO. The data comes from the open
[mledoze/countries](https://github.com/mledoze/countries) dataset. It needs no API key; the
server downloads it over HTTPS on the first call and keeps it in memory.

## Install

Needs Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
```

## Run

```bash
python server.py
```

The server prints nothing and waits for a client. That is normal for STDIO. To run the tests,
which do not need a network connection, use `pytest`.

## Register

Use absolute paths, and point `command` at the Python that has the dependencies installed.

**Claude Code**

```bash
claude mcp add data-explorer -- /absolute/path/to/.venv/bin/python /absolute/path/to/server.py
```

**Claude Desktop** (`claude_desktop_config.json`, then restart the app)

```json
{
  "mcpServers": {
    "data-explorer": {
      "command": "/absolute/path/to/.venv/bin/python",
      "args": ["/absolute/path/to/server.py"]
    }
  }
}
```

## Tool reference

### `search_countries(query, limit=5)`

Finds countries by part of their common or official name, ignoring case and accents.

| Parameter | Type | Rules |
|---|---|---|
| `query` | string | 1 to 100 characters, not blank |
| `limit` | integer | 1 to 50, default 5 |

Example input: `{"query": "guinea", "limit": 2}`

```json
[
  {"name": "Guinea", "capital": "Conakry", "region": "Africa", "subregion": "Western Africa"},
  {"name": "Guinea-Bissau", "capital": "Bissau", "region": "Africa", "subregion": "Western Africa"}
]
```

No matches returns `[]`. A failure returns `[{"error": "..."}]`.

### `get_country_details(name)`

Returns one country's currencies, languages, land borders, and flag URL.

| Parameter | Type | Rules |
|---|---|---|
| `name` | string | 1 to 100 characters, not blank. A common or official name, a 2- or 3-letter code, an alternative spelling, or a distinctive part of the name. |

Example input: `{"name": "Portugal"}`

```json
{
  "name": "Portugal",
  "currencies": [{"code": "EUR", "name": "Euro", "symbol": "€"}],
  "languages": ["Portuguese"],
  "borders": [{"code": "ESP", "name": "Spain"}],
  "flag_url": "https://raw.githubusercontent.com/mledoze/countries/master/data/prt.svg"
}
```

An exact match wins over a partial one, so `Niger` does not return Nigeria. If a partial name
fits several countries, the tool lists them instead of guessing:

```json
{"error": "'korea' matches 2 countries; be more specific", "matches": ["South Korea", "North Korea"]}
```

### Errors

| Situation | Message |
|---|---|
| Blank input | `query must not be empty` / `name must not be empty` |
| Input too long | `name must be at most 100 characters` |
| `limit` out of range | `limit must be between 1 and 50` |
| No such country (`get_country_details`) | `no country found matching 'Narnia'` |
| Timeout | `country data request timed out after 30s; try again` |
| HTTP error | `country data source returned HTTP 503` |
| No connection | `could not reach the country data source (ConnectError)` |
| Bad response body | `country data source returned invalid JSON` or `... an unexpected format` |
