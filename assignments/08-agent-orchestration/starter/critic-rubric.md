# Critic rubric

Return REVISE if any item fails. Otherwise return ACCEPT.

1. **Correctness:** does what `docs/TASKS.md` asks. Realistic and hostile input gives a sensible
   result or a clear 4xx, never a 500 and never a silently wrong quantity.
2. **Tests:** every behavior the code claims has a test that would fail without it, including
   failure cases.
3. **Clarity:** small, readable, consistent with the rest of `main.py`, and documented in the README.

Only blocking problems count. List optional ideas separately; they do not affect the verdict.
