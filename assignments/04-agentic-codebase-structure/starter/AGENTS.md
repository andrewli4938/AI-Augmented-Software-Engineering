# Link Shortener: agent guide

A small FastAPI + SQLite service. `POST /shorten` stores a URL and returns a short code;
`GET /{code}` redirects (307) to the stored URL.

## Where things are

- `main.py`: the whole app (schema, encoding, request models, routes)
- `test_main.py`: behavioral tests through the HTTP API
- `docs/TASKS.md`: the feature backlog, and the source of truth for what a task requires
- `links.db`: created next to `main.py` on import; gitignored, never commit it

## Commands

```bash
pip install -r requirements.txt
pytest                       # run before and after every change
uvicorn main:app --reload    # http://localhost:8000, API docs at /docs
```

## Things that are easy to get wrong

- `GET /{code}` matches any single-segment path. Register new fixed single-segment GET
  routes above it, or they will never be reached, and add their names to
  `RESERVED_ALIASES` so nobody can claim them as an alias.
- A code is either a custom alias or the row id in base62 (`encode`). Both share one
  `UNIQUE` column, so an alias can already hold the next generated code. Keep the retry in
  `shorten`.
- `init_db()` uses `CREATE TABLE IF NOT EXISTS`. Changing that statement does not alter a
  `links.db` that already exists, so a new column needs a migration step too.

## Product boundaries

- Belongs here: creating, resolving, and describing short links.
- Does not belong here: accounts or auth, a frontend, analytics dashboards, background
  workers, an ORM, or a second datastore.
- Keep it to one application module. Ask before adding a dependency.
- Errors are `HTTPException` with a short, lowercase `detail` string.

## Change workflow

1. **Understand**: read the task and the code and tests it touches.
2. **Test**: add a test that fails for the right reason.
3. **Implement**: make the smallest change that passes it.
4. **Verify**: run the full `pytest` suite, then read your own diff.

To implement an item from `docs/TASKS.md`, use the `implement-feature` workflow in
`.claude/skills/implement-feature/SKILL.md`.
