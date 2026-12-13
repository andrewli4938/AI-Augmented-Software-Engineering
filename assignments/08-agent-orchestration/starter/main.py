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
import unicodedata
from contextlib import closing
from fractions import Fraction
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


_INT = "[0-9]{1,12}"
_VULGAR = "[¼-¾⅐-⅞]"
# Cooking fractions in lowest terms, so "80/20 beef" and "6/8 count shrimp" don't match.
_FRACTION = (
    "(?:1[/⁄]2|[12][/⁄]3|[13][/⁄]4|[1-4][/⁄]5|[15][/⁄]6|[1357][/⁄]8|(?:[13579]|1[135])[/⁄]16)"
)
_NUMBER = "(?:{})".format(
    "|".join(
        [
            rf"(?:{_INT}(?:\s+|-))?{_FRACTION}",  # 1/2, 1 1/2, 1-1/2
            rf"(?:{_INT}\s*)?{_VULGAR}",  # ½, 1½
            rf"(?:{_INT})?\.{_INT}",  # 1.5, .5
            _INT,  # 200
        ]
    )
)
# One leading amount or range: "200", "2-3", "2 to 3". "00 flour" is a grade, not an amount.
_QUANTITY = re.compile(
    rf"\s*(?!00)(?P<low>{_NUMBER})(?:(?P<sep>\s*[-–—]\s*|\s+(?:to|or)\s+)(?P<high>{_NUMBER}))?",
    re.IGNORECASE,
)
# The number is a size, percentage, grade or name, or is cut off: "2-inch", "2 percent",
# "21-25 count", "2nd", "7up", "1,5", "1 to a".
_NOT_AN_AMOUNT = re.compile(
    r"\s*(?:[^\s\w]|(?:per\s?cent|pct|in|inch|inches|[cm]m|(?:centi|milli)met(?:er|re)s?"
    r"|count|ct|st|nd|rd|th|up|to)\b)",
    re.IGNORECASE,
)
_NUMBER_WORDS = (
    "half|third|quarter|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|[a-z]+teen"
    "|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred"
)
# Another amount in words: "1 cup or ten tbsp", "1 cup and a bit", "1 cup + another tbsp".
_SECOND_AMOUNT = re.compile(
    rf"\b(?:{_NUMBER_WORDS})\b"
    r"|(?:[-–+&]\s*|\b(?:and|or|plus|minus|less|with)\s+)(?:an?|another|several)\b",
    re.IGNORECASE,
)


def _parse_number(text: str) -> Fraction:
    # "1½" -> "1 1/2"; NFKC spells "½" with the special slash "⁄".
    text = unicodedata.normalize("NFKC", re.sub(f"({_VULGAR})", r" \1", text)).replace("⁄", "/")
    return sum((Fraction(part) for part in text.replace("-", " ").split()), Fraction(0))


def _scale_number(text: str, factor: Fraction) -> str:
    value = _parse_number(text) * factor
    if value.denominator == 1:
        return str(value.numerator)
    if re.search(f"[/⁄]|{_VULGAR}", text) and value.denominator <= 16:
        whole, rest = divmod(value.numerator, value.denominator)
        return f"{whole} {rest}/{value.denominator}" if whole else str(value)
    # Three decimals, or more for tiny amounts so they never round to 0.
    digits = 3
    while value * 10**digits < 100:
        digits += 1
    whole, rest = divmod(round(value * 10**digits), 10**digits)
    return f"{whole}.{rest:0{digits}d}".rstrip("0").rstrip(".")


def _scale_ingredient(ingredient: str, factor: Fraction) -> str | None:
    """Scale the leading amount, or return None if there isn't exactly one clear amount."""
    match = _QUANTITY.match(ingredient)
    if match is None:
        return None
    rest = ingredient[match.end() :]
    # isnumeric() also covers "½" and superscripts such as "¹/₂".
    if any(char.isnumeric() for char in rest):
        return None
    if _NOT_AN_AMOUNT.match(rest) or _SECOND_AMOUNT.search(rest):
        return None
    if match["high"] and _parse_number(match["low"]) > _parse_number(match["high"]):
        return None  # not a range: "1 - 1/2 cups" probably means 1 1/2
    if factor == 1:
        return ingredient  # don't reformat or round
    scaled = _scale_number(match["low"], factor)
    if match["high"]:
        scaled += match["sep"] + _scale_number(match["high"], factor)
    return ingredient[: match.start("low")] + scaled + rest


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
    exact = Fraction(str(factor))  # via str so that 0.1 means exactly 1/10
    ingredients, unscaled = [], []
    for ingredient in recipe["ingredients"]:
        scaled = _scale_ingredient(ingredient, exact)
        if scaled is None:
            unscaled.append(ingredient)
        ingredients.append(ingredient if scaled is None else scaled)
    return {**recipe, "ingredients": ingredients, "unscaled": unscaled}
