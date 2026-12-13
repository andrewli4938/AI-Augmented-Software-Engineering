# Starter — Recipe Box

A tiny FastAPI + SQLite service with a static frontend. Your playground for concurrent
agents and a generator–critic loop.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 45 tests should pass
uvicorn main:app --reload   # http://localhost:8000  (UI at /, docs at /docs)
```

## Endpoints
- `GET /shopping-list?ids=1,2,3` — merged, de-duplicated ingredients
- `POST /recipes` `{ "title": ..., "ingredients": [...], "tags": [...] }`
- `GET /recipes` (optional `?tag=breakfast` filter), `GET /recipes/{id}`
- `GET /recipes/{id}/scaled?factor=2` — recipe with quantities scaled (whole or decimal amounts, like `200 g flour`, `1.5 cups milk` or `3 eggs`; anything else, including fractions, ranges and notes, is returned as is and also listed in `unscaled`)

## Parallel work with git worktrees
```bash
git worktree add ../recipe-task-a -b task-a
git worktree add ../recipe-task-b -b task-b
```

## Files
- `main.py` — the app
- `static/index.html` — minimal UI
- `test_main.py` — pytest suite
- `docs/TASKS.md` — independent tasks (safe to run in parallel)
