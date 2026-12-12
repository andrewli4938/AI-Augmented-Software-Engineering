"""Data Explorer — MCP server for Week 5.

Wraps an open country dataset and exposes it to an agent as MCP tools over STDIO.
Two tools: `search_countries` finds countries by name, `get_country_details` describes one.
Failures come back as data ({"error": ...}) so the agent can read them and recover.

Data source: the open `mledoze/countries` dataset (the data REST Countries was built
on), served as one JSON file from GitHub. No API key. It is fetched over HTTPS on the
first call and cached in memory, so HTTP errors and timeouts are still real failure
modes your tools must handle.

Setup:
    pip install -r requirements.txt
Run (STDIO) — register this command in your MCP client (e.g. Claude Desktop / an IDE):
    python server.py
"""
import unicodedata

import httpx
from mcp.server.fastmcp import FastMCP

DATA_URL = "https://raw.githubusercontent.com/mledoze/countries/master/countries.json"
# Each country has a 3-letter `cca3` code; its flag lives at this URL. The file names are
# lowercase (deu.svg), and GitHub's paths are case-sensitive, so DEU.svg is a 404.
FLAG_URL = "https://raw.githubusercontent.com/mledoze/countries/master/data/{cca3}.svg"

TIMEOUT_SECONDS = 30
MAX_QUERY_LENGTH = 100
MAX_LIMIT = 50
MAX_SUGGESTIONS = 10

mcp = FastMCP("data-explorer")

_countries: list[dict] | None = None  # in-memory cache of the dataset


class DataUnavailable(Exception):
    """The dataset could not be loaded. The message is safe to show to the agent."""


def load_countries() -> list[dict]:
    """Download the dataset once and cache it. Raises DataUnavailable on any failure.

    Only a good response is cached, so a failed call can simply be retried.
    """
    global _countries
    if _countries is None:
        try:
            resp = httpx.get(DATA_URL, timeout=TIMEOUT_SECONDS, follow_redirects=True)
            resp.raise_for_status()
            data = resp.json()
        except httpx.TimeoutException as exc:
            raise DataUnavailable(
                f"country data request timed out after {TIMEOUT_SECONDS}s; try again"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise DataUnavailable(
                f"country data source returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.HTTPError as exc:
            raise DataUnavailable(
                f"could not reach the country data source ({type(exc).__name__})"
            ) from exc
        except ValueError as exc:
            raise DataUnavailable("country data source returned invalid JSON") from exc
        if not isinstance(data, list) or not data:
            raise DataUnavailable("country data source returned an unexpected format")
        _countries = data
    return _countries


def normalize(text: str) -> str:
    """Lowercase, trim, and strip accents, so "Cote d'Ivoire" matches "Côte d'Ivoire"."""
    decomposed = unicodedata.normalize("NFKD", text.strip().casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def validate_text(value: str, field: str) -> str | None:
    """Return an error message if `value` is not usable as a search term."""
    if not value.strip():
        return f"{field} must not be empty"
    if len(value) > MAX_QUERY_LENGTH:
        return f"{field} must be at most {MAX_QUERY_LENGTH} characters"
    return None


def name_contains(country: dict, query: str) -> bool:
    names = country["name"]
    return query in normalize(names["common"]) or query in normalize(names["official"])


def find_exact(countries: list[dict], query: str) -> dict | None:
    """Match a full name or code first, then an alternative spelling such as "Ivory Coast"."""
    for c in countries:
        keys = (c["name"]["common"], c["name"]["official"], c["cca2"], c["cca3"])
        if query in map(normalize, keys):
            return c
    for c in countries:
        if query in map(normalize, c.get("altSpellings", [])):
            return c
    return None


@mcp.tool()
def search_countries(query: str, limit: int = 5) -> list[dict]:
    """Search countries by part of their name.

    Returns a list of {name, capital, region, subregion}, at most `limit` (1-50) items.
    An empty list means nothing matched. On failure, returns [{"error": message}].
    """
    if error := validate_text(query, "query"):
        return [{"error": error}]
    if not 1 <= limit <= MAX_LIMIT:
        return [{"error": f"limit must be between 1 and {MAX_LIMIT}"}]
    try:
        countries = load_countries()
    except DataUnavailable as exc:
        return [{"error": str(exc)}]

    q = normalize(query)
    matches = [c for c in countries if name_contains(c, q)]
    return [
        {
            "name": c["name"]["common"],
            "capital": (c.get("capital") or [None])[0],
            "region": c.get("region"),
            "subregion": c.get("subregion"),
        }
        for c in matches[:limit]
    ]


@mcp.tool()
def get_country_details(name: str) -> dict:
    """Get one country's currencies, languages, land borders, and flag image URL.

    `name` may be a common or official name, a 2- or 3-letter code, or a distinctive part
    of the name. Returns {name, currencies, languages, borders, flag_url}. An empty
    `borders` list means no land neighbours. On failure, returns {"error": message}; if
    several countries match, `matches` lists names to retry with.
    """
    if error := validate_text(name, "name"):
        return {"error": error}
    try:
        countries = load_countries()
    except DataUnavailable as exc:
        return {"error": str(exc)}

    q = normalize(name)
    country = find_exact(countries, q)
    if country is None:
        matches = [c for c in countries if name_contains(c, q)]
        if not matches:
            return {"error": f"no country found matching {name.strip()!r}"}
        if len(matches) > 1:
            return {
                "error": f"{name.strip()!r} matches {len(matches)} countries; be more specific",
                "matches": [c["name"]["common"] for c in matches[:MAX_SUGGESTIONS]],
            }
        country = matches[0]

    names_by_code = {c["cca3"]: c["name"]["common"] for c in countries}
    # Antarctica has no currencies or languages, and the dataset may use [] instead of {}.
    currencies = country.get("currencies") or {}
    languages = country.get("languages") or {}
    return {
        "name": country["name"]["common"],
        "currencies": [
            {"code": code, "name": info.get("name"), "symbol": info.get("symbol")}
            for code, info in currencies.items()
        ],
        "languages": list(languages.values()),
        "borders": [
            {"code": code, "name": names_by_code.get(code)}
            for code in country.get("borders") or []
        ],
        "flag_url": FLAG_URL.format(cca3=country["cca3"].lower()),
    }


if __name__ == "__main__":
    mcp.run()
