"""Offline tests: the network is replaced with httpx.MockTransport responses."""
import httpx
import pytest

import server


def country(common, cca2, cca3, **extra):
    record = {
        "name": {"common": common, "official": extra.pop("official", common)},
        "cca2": cca2,
        "cca3": cca3,
        "capital": ["Capital"],
        "region": "Region",
        "subregion": "Sub",
        "currencies": {},
        "languages": {},
        "borders": [],
        "altSpellings": [],
    }
    return {**record, **extra}


DATASET = [
    country(
        "Germany", "DE", "DEU",
        official="Federal Republic of Germany",
        currencies={"EUR": {"name": "Euro", "symbol": "€"}},
        languages={"deu": "German"},
        borders=["FRA"],
    ),
    country("France", "FR", "FRA", borders=["DEU"]),
    country("Niger", "NE", "NER"),
    country("Nigeria", "NG", "NGA"),
    country("Ivory Coast", "CI", "CIV", altSpellings=["Côte d'Ivoire"]),
    country("Antarctica", "AQ", "ATA", capital=[], currencies=[], languages=[]),
]


@pytest.fixture(autouse=True)
def empty_cache(monkeypatch):
    monkeypatch.setattr(server, "_countries", None)


def serve(monkeypatch, handler):
    """Route server.py's httpx.get through `handler`, and count the calls."""
    calls = []

    def fake_get(url, **_):
        calls.append(url)
        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            return client.get(url)

    monkeypatch.setattr(server.httpx, "get", fake_get)
    return calls


@pytest.fixture
def online(monkeypatch):
    return serve(monkeypatch, lambda request: httpx.Response(200, json=DATASET))


def test_details_returns_full_shape(online):
    assert server.get_country_details("germany") == {
        "name": "Germany",
        "currencies": [{"code": "EUR", "name": "Euro", "symbol": "€"}],
        "languages": ["German"],
        "borders": [{"code": "FRA", "name": "France"}],
        "flag_url": server.FLAG_URL.format(cca3="deu"),
    }


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Niger", "Niger"),  # an exact name beats the substring match on Nigeria
        (" DEU ", "Germany"),
        ("fr", "France"),
        ("cote d'ivoire", "Ivory Coast"),
        ("germ", "Germany"),
    ],
)
def test_details_resolves_names_and_codes(online, name, expected):
    assert server.get_country_details(name)["name"] == expected


def test_details_ambiguous_name_lists_matches(online):
    result = server.get_country_details("nige")
    assert "be more specific" in result["error"]
    assert result["matches"] == ["Niger", "Nigeria"]


def test_details_missing_data_gives_empty_lists(online):
    result = server.get_country_details("Antarctica")
    assert (result["currencies"], result["languages"], result["borders"]) == ([], [], [])


def test_no_match(online):
    assert "no country found" in server.get_country_details("Narnia")["error"]
    assert server.search_countries("Narnia") == []


def test_search_respects_limit_and_missing_capital(online):
    assert len(server.search_countries("n", limit=2)) == 2
    assert server.search_countries("antarctica")[0]["capital"] is None


@pytest.mark.parametrize("text", ["", "   ", "x" * 101])
def test_bad_text_is_rejected_without_a_request(online, text):
    assert "error" in server.search_countries(text)[0]
    assert "error" in server.get_country_details(text)
    assert online == []


@pytest.mark.parametrize("limit", [0, -1, 51])
def test_bad_limit_is_rejected(online, limit):
    assert "limit" in server.search_countries("a", limit=limit)[0]["error"]


def raise_timeout(request):
    raise httpx.ReadTimeout("slow", request=request)


def raise_connect(request):
    raise httpx.ConnectError("refused", request=request)


@pytest.mark.parametrize(
    "handler, message",
    [
        (raise_timeout, "timed out"),
        (raise_connect, "could not reach"),
        (lambda request: httpx.Response(503), "HTTP 503"),
        (lambda request: httpx.Response(200, text="<html>"), "invalid JSON"),
        (lambda request: httpx.Response(200, json={"a": 1}), "unexpected format"),
    ],
)
def test_upstream_failures_are_structured_and_not_cached(monkeypatch, handler, message):
    serve(monkeypatch, handler)
    assert message in server.search_countries("germany")[0]["error"]
    assert message in server.get_country_details("germany")["error"]

    serve(monkeypatch, lambda request: httpx.Response(200, json=DATASET))
    assert server.get_country_details("germany")["name"] == "Germany"


def test_dataset_is_fetched_once(online):
    server.search_countries("germany")
    server.get_country_details("germany")
    assert len(online) == 1
