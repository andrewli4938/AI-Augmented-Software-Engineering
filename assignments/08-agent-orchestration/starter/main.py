"""Recipe Box — starter app for Week 8.

A tiny FastAPI service for recipes and tags, with a static frontend. Use it as the
playground for concurrent multi-agent work and a generator-critic loop.

Run:
    pip install -r requirements.txt
    uvicorn main:app --reload
    # open http://localhost:8000/
Test:
    pytest
"""
import json
import re
import sqlite3
from contextlib import closing
from decimal import MAX_EMAX, MAX_PREC, MIN_EMIN, Context, Decimal
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE = Path(__file__).parent
DB_PATH = BASE / "recipes.db"

app = FastAPI(title="Recipe Box")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_db()) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS recipes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                ingredients TEXT NOT NULL,  -- JSON list of strings
                tags        TEXT NOT NULL   -- JSON list of strings
            )"""
        )
        conn.commit()


init_db()


class RecipeIn(BaseModel):
    title: str
    ingredients: list[str] = []
    tags: list[str] = []


def _row_to_recipe(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": json.loads(row["ingredients"]),
        "tags": json.loads(row["tags"]),
    }


# Supported ingredients look like "200 g flour", "200g flour" or "3 eggs".
# The full rules are in the "Scaling contract" section of critic-rubric.md.
_UNITS = "g kg mg ml l oz lb tsp tbsp cup cups".split()
_INGREDIENT = re.compile(
    r"(?P<amount>[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
    rf"(?P<unit>(?: ?(?:{'|'.join(_UNITS)}))? )"
    r"(?P<name>.+)"
)
# In a name, these suggest a second amount ("1 lb beef or 1 cup") or a size ("2 inch ginger").
_NOT_IN_NAME = {
    *_UNITS,
    *"percent percentage pct cent".split(),
    *"in inch inches ft foot feet yd yard yards mm cm dm m".split(),
    *"millimeter millimeters centimeter centimeters decimeter decimeters meter meters".split(),
    *"millimetre millimetres centimetre centimetres decimetre decimetres metre metres".split(),
}
# The default context rounds to 28 digits; this one never rounds a product.
_EXACT = Context(prec=MAX_PREC, Emax=MAX_EMAX, Emin=MIN_EMIN)


def _scale_ingredient(ingredient: str, factor: Decimal) -> str | None:
    """Scale the amount, or return None if the format isn't supported."""
    match = _INGREDIENT.fullmatch(ingredient)
    if match is None:
        return None
    words = re.split("[ '’-]+", match["name"])
    if not "".join(words).isalpha() or any(word.lower() in _NOT_IN_NAME for word in words):
        return None
    amount = Decimal(match["amount"])
    if amount == 0:
        return None
    scaled = _EXACT.multiply(amount, factor).normalize(_EXACT)
    return f"{scaled:f}{match['unit']}{match['name']}"


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/shopping-list")
def shopping_list(ids: str):
    try:
        recipe_ids = [int(part) for part in ids.split(",")]
    except ValueError:
        raise HTTPException(status_code=422, detail="ids must be comma-separated integers")
    merged: dict[str, str] = {}  # normalized name -> first spelling seen
    for recipe_id in recipe_ids:
        try:
            recipe = get_recipe(recipe_id)
        except OverflowError:  # larger than SQLite's 64-bit integers
            raise HTTPException(status_code=404, detail="unknown recipe")
        for ingredient in recipe["ingredients"]:
            name = ingredient.strip()
            if name:
                merged.setdefault(name.casefold(), name)
    return list(merged.values())


@app.post("/recipes")
def create_recipe(recipe: RecipeIn):
    with closing(get_db()) as conn:
        cur = conn.execute(
            "INSERT INTO recipes (title, ingredients, tags) VALUES (?, ?, ?)",
            (recipe.title, json.dumps(recipe.ingredients), json.dumps(recipe.tags)),
        )
        conn.commit()
        rid = cur.lastrowid
    return {"id": rid, **recipe.model_dump()}


@app.get("/recipes")
def list_recipes(tag: str | None = None):
    with closing(get_db()) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY id").fetchall()
    recipes = [_row_to_recipe(r) for r in rows]
    if tag is not None:
        recipes = [r for r in recipes if tag in r["tags"]]
    return recipes


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


@app.get("/recipes/{recipe_id}/scaled")
def scale_recipe(recipe_id: int, factor: Annotated[float, Query(gt=0, allow_inf_nan=False)]):
    try:
        recipe = get_recipe(recipe_id)
    except OverflowError:  # larger than SQLite's 64-bit integers
        raise HTTPException(status_code=404, detail="unknown recipe")
    exact = Decimal(str(factor))  # via str so that 0.1 means exactly 1/10
    ingredients, unscaled = [], []
    for ingredient in recipe["ingredients"]:
        scaled = _scale_ingredient(ingredient, exact)
        if scaled is None:
            unscaled.append(ingredient)
        ingredients.append(ingredient if scaled is None else scaled)
    return {**recipe, "ingredients": ingredients, "unscaled": unscaled}
