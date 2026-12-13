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


def _create_with_ingredients(*ingredients):
    r = client.post("/recipes", json={"title": "Shopping", "ingredients": list(ingredients)})
    return r.json()["id"]


def test_shopping_list_merges_in_order_without_duplicates():
    a = _create_with_ingredients("flour", "milk")
    b = _create_with_ingredients("milk", "eggs")
    r = client.get("/shopping-list", params={"ids": f"{a},{b}"})
    assert r.status_code == 200
    assert r.json() == ["flour", "milk", "eggs"]
    r = client.get("/shopping-list", params={"ids": f"{b}, {a}"})
    assert r.json() == ["milk", "eggs", "flour"]


def test_shopping_list_ignores_case_whitespace_and_blanks():
    a = _create_with_ingredients("Flour", " milk ", "")
    b = _create_with_ingredients("flour", "Milk", "  ")
    r = client.get("/shopping-list", params={"ids": f"{a},{b}"})
    assert r.json() == ["Flour", "milk"]


def test_shopping_list_keeps_different_quantities_separate():
    rid = _create_with_ingredients("200 g flour", "100 g flour")
    r = client.get("/shopping-list", params={"ids": str(rid)})
    assert r.json() == ["200 g flour", "100 g flour"]


def test_shopping_list_repeated_id_and_empty_recipe():
    a = _create_with_ingredients("salt")
    empty = _create_with_ingredients()
    assert client.get("/shopping-list", params={"ids": f"{a},{a},{empty}"}).json() == ["salt"]
    r = client.get("/shopping-list", params={"ids": str(empty)})
    assert r.status_code == 200
    assert r.json() == []


def test_shopping_list_unknown_recipe_404():
    rid = _create_with_ingredients("salt")
    for unknown in ("0", "9" * 30):
        r = client.get("/shopping-list", params={"ids": f"{rid},{unknown}"})
        assert r.status_code == 404


def test_shopping_list_invalid_ids_422():
    assert client.get("/shopping-list").status_code == 422
    for ids in ("", "abc", "1,abc", "1,,2", "1,", "1.5"):
        r = client.get("/shopping-list", params={"ids": ids})
        assert r.status_code == 422, ids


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
