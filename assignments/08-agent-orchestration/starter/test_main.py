from uuid import uuid4

import pytest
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


def _scaled(factor, *ingredients):
    rid = _create_with_ingredients(*ingredients)
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": factor})
    assert r.status_code == 200
    return r.json()


def test_scaled_returns_recipe_and_leaves_original_unchanged():
    body = {"title": "Bread", "ingredients": ["200 g flour", "salt"], "tags": ["baking"]}
    rid = client.post("/recipes", json=body).json()["id"]
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": 2})
    assert r.status_code == 200
    assert r.json() == {
        **body,
        "id": rid,
        "ingredients": ["400 g flour", "salt"],
        "unscaled": ["salt"],
    }
    assert client.get(f"/recipes/{rid}").json() == {**body, "id": rid}


@pytest.mark.parametrize(
    "factor, ingredient, expected",
    [
        (2, "200 g flour", "400 g flour"),
        (2, "200g flour", "400g flour"),
        (0.5, "3 eggs", "1.5 eggs"),
        (2, "1.5 l milk", "3 l milk"),
        (2, ".5 l milk", "1 l milk"),
        (2, "2 garlic cloves", "4 garlic cloves"),  # starts with "g", but that's not a unit
        (2, "2 cups all-purpose flour", "4 cups all-purpose flour"),
        (2, "1 tsp baker's yeast", "2 tsp baker's yeast"),
        (2, "1 tsp baker’s yeast", "2 tsp baker’s yeast"),
        (2, "3 jalapeños", "6 jalapeños"),
        # exact at any size
        (3, "0.1 l oil", "0.3 l oil"),
        (0.001, "1.23456 g yeast", "0.00123456 g yeast"),
        (2, "4" * 5000 + " g flour", "8" * 5000 + " g flour"),
        ("1e300", "1 egg", "1" + "0" * 300 + " egg"),
        ("1e-300", "1 egg", "0." + "0" * 299 + "1 egg"),
    ],
)
def test_scaled_supported_formats(factor, ingredient, expected):
    body = _scaled(factor, ingredient)
    assert body["ingredients"] == [expected]
    assert body["unscaled"] == []


@pytest.mark.parametrize("unit", "g kg mg ml l oz lb tsp tbsp cup cups".split())
def test_scaled_units(unit):
    second_amount = f"1 egg or {unit} milk"
    body = _scaled(2, f"1 {unit} milk", f"1{unit} milk", second_amount)
    assert body["ingredients"] == [f"2 {unit} milk", f"2{unit} milk", second_amount]
    assert body["unscaled"] == [second_amount]


def test_scaled_returns_unsupported_formats_as_written():
    ingredients = [
        "",
        "salt",
        "flour 200 g",
        # amounts
        "0 eggs",
        "00 flour",
        "-1 eggs",
        "1. eggs",
        "1,5 kg flour",
        "1/2 cup milk",
        "1 1/2 cups milk",
        "½ cup milk",
        "1 ½ cups milk",
        "2-3 eggs",
        "2 to 3 eggs",
        # no name, or no space before it
        "200 g",
        "200 g -",
        "7up",
        # names
        "1 onion, chopped",
        "1 (large) onion",
        "1 egg + yolk",
        "1 egg\tyolk",
        "1 egg\n",
        "2% milk",
        "2-inch piece ginger",
        "2 Inch piece ginger",
    ]
    body = _scaled(2, *ingredients)
    assert body["ingredients"] == ingredients
    assert body["unscaled"] == ingredients


def test_scaled_rejects_lengths_and_percentages():
    words = (
        "percent percentage pct cent "
        "in inch inches ft foot feet yd yard yards mm cm dm m "
        "millimeter millimeters centimeter centimeters decimeter decimeters meter meters "
        "millimetre millimetres centimetre centimetres decimetre decimetres metre metres"
    ).split()
    ingredients = [f"2 {word} ginger" for word in words]
    assert _scaled(2, *ingredients)["unscaled"] == ingredients


def test_scaled_invalid_factor_422():
    rid = _create_with_ingredients("200 g flour")
    assert client.get(f"/recipes/{rid}/scaled").status_code == 422
    for factor in ("0", "-1", "abc", "", "nan", "inf"):
        r = client.get(f"/recipes/{rid}/scaled", params={"factor": factor})
        assert r.status_code == 422, factor


def test_scaled_unknown_recipe_404():
    for unknown in ("0", "9" * 30):
        assert client.get(f"/recipes/{unknown}/scaled", params={"factor": 2}).status_code == 404
