# Starter — Habit Tracker

A tiny FastAPI + SQLite service for habits and daily check-ins. You'll add two features
on branches, open PRs, and run an AI reviewer.

## Setup
```bash
pip install -r requirements.txt
pytest                      # all tests should pass
uvicorn main:app --reload   # http://localhost:8000  (docs at /docs)
```

## Guardrails
```bash
pip install -r requirements-dev.txt
./check.sh                  # ruff, black --check, pytest; exits non-zero on any failure
ruff check --fix . && black .   # fix what can be fixed automatically
```
Run `./check.sh` before every commit.

## Endpoints
- `POST /habits` `{ "name": ... }`
- `GET /habits`
- `POST /habits/{id}/checkin` `{ "day": "2026-09-22" }`
- `GET /habits/{id}/checkins`
- `GET /habits/{id}/streak`: `{ "habit_id": 1, "streak": 3 }`, the consecutive days with a
  check-in, ending today. It is 0 until today is checked in. "Today" is the server's local date.

## Files
- `main.py` — the app
- `test_main.py` — pytest suite
- `docs/TASKS.md` — the two features to implement
