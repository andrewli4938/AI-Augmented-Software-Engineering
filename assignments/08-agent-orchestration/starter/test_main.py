from fractions import Fraction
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


def _scaled_response(factor, *ingredients):
    rid = _create_with_ingredients(*ingredients)
    r = client.get(f"/recipes/{rid}/scaled", params={"factor": factor})
    assert r.status_code == 200
    return r.json()


def _scaled(factor, *ingredients):
    """Scale ingredients that should all be recognized."""
    body = _scaled_response(factor, *ingredients)
    assert body["unscaled"] == []
    return body["ingredients"]


def _assert_unscaled(*ingredients):
    """Check that ingredients come back unchanged and are all reported."""
    body = _scaled_response(2, *ingredients)
    assert body["ingredients"] == list(ingredients)
    assert body["unscaled"] == list(ingredients)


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
        (1, "200 g flour", "200 g flour"),
        (0.5, "3 eggs", "1.5 eggs"),
        (2, "200g flour", "400g flour"),
        (2, " 1.5 l milk", " 3 l milk"),
        (2, ".5 l milk", "1 l milk"),
        (3, "0.1 l oil", "0.3 l oil"),
        (0.3333, "100 g sugar", "33.33 g sugar"),
        (0.001, "1.5 g yeast", "0.0015 g yeast"),
        # fractions stay fractions when the result is a simple one
        (3, "1/2 cup milk", "1 1/2 cup milk"),
        (0.5, "1/2 cup milk", "1/4 cup milk"),
        (2, "1 1/2 cups milk", "3 cups milk"),
        (2, "1-1/2 cups milk", "3 cups milk"),
        (3, "½ cup milk", "1 1/2 cup milk"),
        (2, "1½ cups milk", "3 cups milk"),
        (0.3, "1/3 cup milk", "1/10 cup milk"),
        (0.33, "1/2 cup milk", "0.165 cup milk"),
        # ranges scale at both ends
        (2, "2-3 eggs", "4-6 eggs"),
        (2, "2 to 3 eggs", "4 to 6 eggs"),
        (2, "1/2 – 3/4 cup milk", "1 – 1 1/2 cup milk"),
        (2, "2—3 eggs", "4—6 eggs"),
        (2, "2 or 3 eggs", "4 or 6 eggs"),
        (3, "1⁄2 cup milk", "1 1/2 cup milk"),
        (2, "2 TO 3 eggs", "4 TO 6 eggs"),
        (2, "1 ½ cups milk", "3 cups milk"),
        (2, "⅛ tsp salt", "1/4 tsp salt"),
        (2, "1/16 tsp salt", "1/8 tsp salt"),
        # later text that isn't a second amount
        (2, "1 tsp salt and pepper", "2 tsp salt and pepper"),
        (2, "1 tsp salt, to taste", "2 tsp salt, to taste"),
        (2, "200 g flour, plus extra for dusting", "400 g flour, plus extra for dusting"),
        (2, "2 cups flour (sifted)", "4 cups flour (sifted)"),
        (2, "1 dozen eggs", "2 dozen eggs"),
        (2, "2 cups all-purpose flour", "4 cups all-purpose flour"),
        (2, "2 or more eggs", "4 or more eggs"),
    ],
)
def test_scaled_quantities(factor, ingredient, expected):
    assert _scaled(factor, ingredient) == [expected]


def test_scaled_leaves_text_without_a_leading_amount_unchanged():
    ingredients = [
        "salt",
        "",
        "flour 200 g",
        "2% milk",
        "00 flour",
        "2-inch piece ginger",
        "1/0 cup milk",
        "1,5 kg flour",
        "1,000 g flour",
        "2 percent milk",
        "2 Percent milk",
        "2 inch piece ginger",
        "2 inches ginger",
        "2 cm piece ginger",
        "5 mm slice ginger",
        "2 in. piece ginger",
        "2 centimeter piece ginger",
        "2 centimetres ginger",
        "2 millimeter slice ginger",
        "1 per cent milk",
        "2 pct milk",
        # ratios, grades and names
        "80/20 ground beef",
        "90/10 lean ground beef",
        "21/25 count shrimp",
        "10/12 shrimp",
        "6/8 shrimp",
        "21-25 count shrimp",
        "21-25 ct shrimp",
        "1st egg",
        "2nd egg",
        "3rd egg",
        "4th egg",
        "7up",
        '2" piece ginger',
        "9" * 5000 + " g flour",
    ]
    _assert_unscaled(*ingredients)


@pytest.mark.parametrize(
    "ingredient",
    [
        # sizes, percentages and invalid fractions after a mixed number or range
        "1 1/2-inch piece ginger",
        "1 ½-inch piece ginger",
        "2 to 3-inch piece ginger",
        "2-3-inch piece ginger",
        "1 1/2% milk",
        "2-3% milk",
        "2 1/0 cups milk",
        # space-grouped thousands
        "1 500 g flour",
        "1 000 g flour",
        "1 500 g flour",
        "1 000-1 500 g flour",
        # compound amounts
        "2 and 1/2 cups milk",
        "1 and a half cups milk",
        "1 / 2 cup milk",
        "1 1 / 2 cups milk",
        "1 cup plus 2 tbsp milk",
        "8 fl oz or 240 ml milk",
        "200 g/7 oz flour",
        "200 g - 300 g flour",
        "1 lb 2 oz beef",
        "1 lb, 2 oz beef",
        "1 lb 2 1/2 oz beef",
        "1 cup 2 tbsp milk",
        "1 kg 200 g flour",
        "2 & 1/2 cups milk",
        "100 g butter + 20 g oil",
        "1 cup plus ½ tbsp milk",
        "1 and half cups milk",
        "1 cup and a half milk",
        "1 cup plus a tbsp milk",
        "1 cup or an egg",
        # second numbers that aren't amounts are skipped too, to keep the rule simple
        "1 14-oz can tomatoes",
        "2 x 400 g cans tomatoes",
        "1 cup 2% milk",
        "200 g 00 flour",
        "1 cup half and half",
        # amounts in parentheses
        "1 (and 1/2) cups milk",
        "1 (14-oz) can tomatoes",
        "200 g (7 oz) flour",
        # descending ranges, which are probably mixed numbers
        "1 - 1/2 cups milk",
        "1–1/2 cups milk",
        "3-2 eggs",
        # amounts written in words
        "1 cup plus half a cup milk",
        "1 cup plus half cup milk",
        "1 cup plus seven tbsp milk",
        "1 cup and a bit milk",
        "1 cup plus another tbsp milk",
        "1 cup minus a tbsp milk",
        "1 cup less a tbsp milk",
        "1 cup with a tbsp milk",
        "1 cup plus several tbsp milk",
        "1 cup + a tbsp milk",
        "1 cup +a tbsp milk",
        "1 cup & a tbsp milk",
        "1 cup - a tbsp milk",
        "1 cup – a tbsp milk",
        "1 cup milk + another cup cream",
        # superscript fractions
        "2 ¹/₂ cups milk",
        "2¹/₂ cups milk",
        "¹/₂ cup milk",
        "1 to ten eggs",
        "2 to seven eggs",
        "1 TO TWO eggs",
        "1 to a dozen eggs",
        "1 cup OR TEN tbsp milk",
    ],
)
def test_scaled_never_scales_only_part_of_an_amount(ingredient):
    _assert_unscaled(ingredient)


def test_scaled_recognizes_every_number_word():
    words = (
        "half third quarter one two three four five six seven eight nine ten eleven twelve "
        "thirteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred"
    ).split()
    _assert_unscaled(*[f"1 cup or {word} tbsp milk" for word in words])


def test_scaled_recognizes_every_cooking_fraction():
    fractions = (
        "1/2 1/3 2/3 1/4 3/4 1/5 2/5 3/5 4/5 1/6 5/6 1/8 3/8 5/8 7/8 "
        "1/16 3/16 5/16 7/16 9/16 11/16 13/16 15/16"
    ).split()
    ingredients = [f"{fraction} cup milk" for fraction in fractions]
    expected = [f"{16 * Fraction(fraction)} cup milk" for fraction in fractions[-8:]]
    assert _scaled(16, *ingredients)[-8:] == expected


def test_scaled_reports_skipped_ingredients_in_order():
    notes = ["2 onions, cut in half", "2 carrots, cut into 1-inch pieces", "200 g 70% chocolate"]
    body = _scaled_response(2, notes[0], "200 g flour", *notes[1:])
    assert body["ingredients"] == [notes[0], "400 g flour", *notes[1:]]
    assert body["unscaled"] == notes


def test_scaled_by_one_changes_nothing():
    ingredients = ["1.23456 g salt","½ cup milk", "1.50 l water"]
    assert _scaled(1, *ingredients) == ingredients


def test_scaled_handles_extreme_values():
    assert _scaled("1e300", "1 egg") == ["1" + "0" * 300 + " egg"]
    assert _scaled("1e-300", "1 egg") == ["0." + "0" * 299 + "1 egg"]
    assert _scaled(0.5, "0 eggs") == ["0 eggs"]


def test_scaled_invalid_factor_422():
    rid = _create_with_ingredients("200 g flour")
    assert client.get(f"/recipes/{rid}/scaled").status_code == 422
    for factor in ("0", "-1", "abc", "", "nan", "inf"):
        r = client.get(f"/recipes/{rid}/scaled", params={"factor": factor})
        assert r.status_code == 422, factor


def test_scaled_unknown_recipe_404():
    for unknown in ("0", "9" * 30):
        assert client.get(f"/recipes/{unknown}/scaled", params={"factor": 2}).status_code == 404
