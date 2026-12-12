---
paths:
  - "test_*.py"
  - "tests/**/*.py"
---

# Test conventions

- Test through the public HTTP API with `TestClient`. Do not call route functions or
  helpers directly, and do not query `links.db`.
- Cover at least one success and one failure or edge case per behavior.
- Assert on what a client can see: status code, JSON body, `Location` header.
- Pass `follow_redirects=False` when requesting a short code; otherwise the client tries
  to fetch the target site.
- Every test must pass alone, in any order, and on a second run. `links.db` persists
  between runs, so generate unique values (for example with `uuid4`) for anything that
  must not already exist, and never assert on a specific generated code.
