# Bookstore (security exercise)

This started as a deliberately vulnerable app. The planted issues, listed in the header of `main.py`,
are fixed on this branch, and `writeup.md` explains how. It is still a teaching example: it has no
login or rate limiting, so do not deploy it.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 7 tests should pass
uvicorn main:app --reload   # http://localhost:8000  (docs at /docs)
```

## Scan
```bash
semgrep scan --config auto --config semgrep-rules .
pip-audit -r requirements.txt
```
`semgrep-rules/` holds local rules for problems that the free `auto` rules miss.

## Configuration
| Variable | Default |
|---|---|
| `BOOKSTORE_API_KEY`, `BOOKSTORE_SECRET_TOKEN` | none |
| `BOOKSTORE_ALLOWED_ORIGINS` | `http://localhost:8000` (comma-separated) |
| `OLLAMA_MODEL` | `llama3.1:8b` |

## Endpoints
- `GET /books?q=...`, `GET /books/{id}`
- `POST /reviews` `{ "book_id": 1, "text": ... }`, `GET /reviews/{id}`
- `POST /summarize-review` `{ "text": ... }` — needs Ollama running (`llama3.1:8b`) for
  the prompt-injection exercise

## Files
- `main.py` — the app (planted-issue list in the header)
- `static/index.html` — frontend
- `test_main.py` — pytest suite (non-LLM paths)
