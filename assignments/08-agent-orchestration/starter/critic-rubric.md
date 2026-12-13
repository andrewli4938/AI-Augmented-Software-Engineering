# Critic rubric

Return REVISE if any item fails. Otherwise return ACCEPT.

1. **Correctness:** does what `docs/TASKS.md` asks. Realistic and hostile input gives a sensible
   result or a clear 4xx, never a 500 and never a silently wrong quantity.
2. **Tests:** every behavior the code claims has a test that would fail without it, including
   failure cases.
3. **Clarity:** small, readable, consistent with the rest of `main.py`, and documented in the README.

Only blocking problems count. List optional ideas separately; they do not affect the verdict.

## Scaling contract

Added by the supervisor after round 5, because "quantities" in the task had no agreed limits.
`GET /recipes/{id}/scaled` supports exactly these ingredient formats:

- `<amount> <unit> <name>`, `<amount><unit> <name>`, or `<amount> <name>`
- **amount:** a whole number or a decimal with `.`, greater than 0
- **unit:** one entry from a short fixed list (g, kg, mg, ml, l, oz, lb, tsp, tbsp, cup, cups)
- **name:** letters, spaces, hyphens, and apostrophes only, and no word that is a unit, a length, or
  a percentage (for example inch, cm, percent)

Everything else, including fractions, ranges, and notes after a comma, is returned exactly as written
and listed in `unscaled`. Amounts spelled as words ("2 to three eggs") and names that start with a
number ("5 spice powder") are known limits and out of scope.

A problem is blocking only if the endpoint breaks this contract, crashes, or breaks items 2 or 3.
