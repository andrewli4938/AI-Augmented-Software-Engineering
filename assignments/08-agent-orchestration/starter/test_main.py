from uuid import uuid4

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_create_and_get_recipe():
    r = client.post(
        "/recipes",
        json={"title": "Pancakes", "ingredients": ["flour", "milk"], "tags": ["breakfast"]},
    )
    assert r.status_code == 200
    rid = r.json()["id"]
    r2 = client.get(f"/recipes/{rid}")
    assert r2.status_code == 200
    assert r2.json()["title"] == "Pancakes"
    assert r2.json()["tags"] == ["breakfast"]


def test_list_recipes():
    client.post("/recipes", json={"title": "Toast"})
    r = client.get("/recipes")
    assert r.status_code == 200
    assert any(rec["title"] == "Toast" for rec in r.json())


def _create_tagged(*tags):
    r = client.post("/recipes", json={"title": "Tagged", "tags": list(tags)})
    assert r.status_code == 200
    return r.json()["id"]


def _ids_for_tag(tag):
    r = client.get("/recipes", params={"tag": tag})
    assert r.status_code == 200
    return [rec["id"] for rec in r.json()]


# recipes.db persists between runs, so these tests use unique tags.
def test_filter_by_tag_returns_only_matching_recipes():
    tag, other = uuid4().hex, uuid4().hex
    first = _create_tagged(tag)
    _create_tagged(other)
    _create_tagged()
    second = _create_tagged(other, tag)
    assert _ids_for_tag(tag) == [first, second]


def test_filter_by_unknown_tag_returns_empty_list():
    assert _ids_for_tag(uuid4().hex) == []


def test_filter_by_tag_is_an_exact_match():
    tag = f"tag-{uuid4().hex}"
    _create_tagged(tag)
    assert _ids_for_tag(tag[:-1]) == []
    assert _ids_for_tag(tag.upper()) == []


def test_filter_by_tag_with_special_characters():
    tag = f'crème & "50%" {uuid4().hex}'
    rid = _create_tagged(tag)
    assert _ids_for_tag(tag) == [rid]


def test_filter_by_empty_tag_does_not_return_everything():
    rid = _create_tagged(uuid4().hex)
    assert rid not in _ids_for_tag("")


def test_unknown_recipe_404():
    r = client.get("/recipes/99999")
    assert r.status_code == 404
