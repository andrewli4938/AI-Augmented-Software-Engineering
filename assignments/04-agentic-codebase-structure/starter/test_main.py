import string
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_shorten_and_redirect():
    r = client.post("/shorten", json={"url": "https://example.com"})
    assert r.status_code == 200
    code = r.json()["code"]
    assert code
    r2 = client.get(f"/{code}", follow_redirects=False)
    assert r2.status_code == 307
    assert r2.headers["location"] == "https://example.com"


def test_rejects_bad_url():
    r = client.post("/shorten", json={"url": "ftp://nope"})
    assert r.status_code == 400


def test_unknown_code_404():
    r = client.get("/does-not-exist", follow_redirects=False)
    assert r.status_code == 404


def unique_alias() -> str:
    return f"alias-{uuid4().hex}"


def assert_redirects(code: str, url: str) -> None:
    r = client.get(f"/{code}", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == url


def test_custom_alias_is_used_as_code():
    alias = unique_alias()
    r = client.post("/shorten", json={"url": "https://example.com/a", "alias": alias})
    assert r.status_code == 200
    assert r.json() == {"code": alias, "short_url": f"/{alias}"}
    assert_redirects(alias, "https://example.com/a")


def test_null_alias_generates_a_code():
    r = client.post("/shorten", json={"url": "https://example.com/null", "alias": None})
    assert r.status_code == 200
    assert_redirects(r.json()["code"], "https://example.com/null")


def test_duplicate_alias_409_keeps_original_link():
    alias = unique_alias()
    first = client.post("/shorten", json={"url": "https://example.com/first", "alias": alias})
    assert first.status_code == 200
    second = client.post("/shorten", json={"url": "https://example.com/second", "alias": alias})
    assert second.status_code == 409
    assert_redirects(alias, "https://example.com/first")


def test_alias_matching_generated_code_409():
    code = client.post("/shorten", json={"url": "https://example.com/gen"}).json()["code"]
    r = client.post("/shorten", json={"url": "https://example.com/other", "alias": code})
    assert r.status_code == 409
    assert_redirects(code, "https://example.com/gen")


@pytest.mark.parametrize("alias", ["", "a/b", "a b", "a?b", "café", "trailing\n", "x" * 65])
def test_invalid_alias_400(alias):
    r = client.post("/shorten", json={"url": "https://example.com", "alias": alias})
    assert r.status_code == 400


@pytest.mark.parametrize("alias", ["docs", "redoc"])
def test_alias_shadowed_by_builtin_route_409(alias):
    r = client.post("/shorten", json={"url": "https://example.com", "alias": alias})
    assert r.status_code == 409


def next_code(code: str) -> str:
    """Return the base62 code that follows `code`."""
    digits = string.ascii_letters + string.digits
    stripped = code.rstrip(digits[-1])
    rollover = digits[0] * (len(code) - len(stripped))
    if not stripped:
        return digits[1] + rollover
    return stripped[:-1] + digits[digits.index(stripped[-1]) + 1] + rollover


def test_generated_code_skips_one_already_claimed_as_alias():
    code = client.post("/shorten", json={"url": "https://example.com/start"}).json()["code"]
    # The alias row itself uses up the next id, so claim the code after that one.
    alias = next_code(next_code(code))
    claimed = client.post("/shorten", json={"url": "https://example.com/claimed", "alias": alias})
    assert claimed.status_code == 200
    assert claimed.json()["code"] == alias

    r = client.post("/shorten", json={"url": "https://example.com/generated"})
    assert r.status_code == 200
    assert r.json()["code"] != alias
    assert_redirects(r.json()["code"], "https://example.com/generated")
    assert_redirects(alias, "https://example.com/claimed")
