# Week 5 writeup: Data Explorer MCP server

**Client:** Claude Code 2.1.346, with the server registered over STDIO and every built-in tool
turned off, so the MCP tools were its only source of data.

## Transcript

Germany's result is shortened here. Everything else is as returned.

**Prompt:** Use the data-explorer tools to answer. 1) Which countries have "guinea" in their
name? 2) For Germany: currencies, languages, neighbours and flag URL. 3) Try
get_country_details with "korea", then with an empty string, then with "Narnia", and tell me
what came back each time.

```text
CALL    search_countries {"query": "guinea", "limit": 50}
RESULT  [{"name": "Guinea", "capital": "Conakry", "region": "Africa", "subregion": "Western Africa"},
         {"name": "Guinea-Bissau", "capital": "Bissau", "region": "Africa", "subregion": "Western Africa"},
         {"name": "Equatorial Guinea", "capital": "Ciudad de la Paz", "region": "Africa", "subregion": "Middle Africa"},
         {"name": "Papua New Guinea", "capital": "Port Moresby", "region": "Oceania", "subregion": "Melanesia"}]

CALL    get_country_details {"name": "Germany"}
RESULT  {"name": "Germany",
         "currencies": [{"code": "EUR", "name": "Euro", "symbol": "€"}],
         "languages": ["German"],
         "borders": [{"code": "AUT", "name": "Austria"}, {"code": "BEL", "name": "Belgium"}, ... 9 in total],
         "flag_url": "https://raw.githubusercontent.com/mledoze/countries/master/data/deu.svg"}

CALL    get_country_details {"name": "korea"}
RESULT  {"error": "'korea' matches 2 countries; be more specific", "matches": ["South Korea", "North Korea"]}

CALL    get_country_details {"name": ""}
RESULT  {"error": "name must not be empty"}

CALL    get_country_details {"name": "Narnia"}
RESULT  {"error": "no country found matching 'Narnia'"}
```

**Answer (excerpt):** "The name is ambiguous. It also returned a `matches` list to retry with:
South Korea and North Korea."

## How errors are handled

- **Bad input** is rejected before any request: blank text, text over 100 characters, and a
  `limit` outside 1 to 50. The starter's `matches[:limit]` quietly gave wrong results for
  negative limits.
- **Upstream failures** all go through `load_countries`, which turns timeouts, HTTP errors,
  connection errors, and malformed bodies into one `DataUnavailable` exception with a short
  message. Both tools return it as data, so the server keeps running.
- **Retries work**, because only a good response is cached.
- **No result and too many results** are different answers. Search returns an empty list.
  Details returns an error, plus the candidate names when the input was ambiguous.

The 22 tests in `test_server.py` cover these cases with a mock HTTP transport, so they run
without a network connection.

**A problem in the starter:** its comment suggests filling `FLAG_URL` with `cca3`, which is
uppercase. The files are lowercase, so `DEU.svg` returns a 404 and `deu.svg` a 200. The server
lowercases the code.

## What I learned

A tool's return value is context, so its shape decides what the agent can do next. Each raw
country record includes translations, demonyms, and coordinates that would only fill the context
window, so the server returns just the fields a question needs. Border codes come with country
names, which saves the agent from guessing or making more calls. Errors are context too: listing
the two Koreas gives the agent a next step, while a stack trace would not. The server is also a
boundary, since the agent can reach this one dataset through two read-only functions and nothing
else.
