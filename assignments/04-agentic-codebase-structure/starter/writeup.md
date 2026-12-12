# Week 4 writeup: agent-ready link shortener

**Agent:** Claude Code 2.1.346. **Feature:** task 1, custom alias.

## 1. What is in `AGENTS.md`

It covers what the service does, where the files are, the install, run, and test commands,
product boundaries, and the change workflow. It also lists three traps: the catch-all
`GET /{code}` route, codes sharing one `UNIQUE` column, and `CREATE TABLE IF NOT EXISTS` not
migrating an old database. Any task can hit these, so the file should always be loaded.

## 2. The scoped instruction

`.claude/rules/testing.md` holds the test conventions. Its `paths` patterns are `test_*.py`
and `tests/**/*.py`, so it loads only when the agent works with a matching file. A README or
schema question does not need advice on test isolation, and loading it anyway would spend
context and dilute the repository-wide guidance. Its most specific rule is that `links.db`
persists between runs, so tests must generate unique values. A fixed alias would pass once
and then fail with a 409 on every later run.

## 3. The reusable workflow

The `implement-feature` skill encodes the seven steps: read, inspect, state the expected
behavior, add a failing test, implement the smallest change, run `pytest`, and summarize. It
runs `pytest` twice to catch tests that depend on an empty database.

## 4. How Claude Code finds each artifact

| Artifact | Discovery |
|---|---|
| `AGENTS.md` | Claude Code loads `CLAUDE.md`, whose only line imports `@AGENTS.md`. Tools that read `AGENTS.md` natively need no shim. |
| `.claude/rules/testing.md` | Loaded when a file matching `paths` is read |
| `.claude/skills/implement-feature/SKILL.md` | Run with `/implement-feature <task>`, or chosen from its description |

## 5. What planning and review improved

The three stages were separate steps. Planning and review were told not to edit, and the
review ran in a new session without the implementation history.

**Planning** found a bug that the task does not mention. Someone can claim `c` as an alias
before row 2 exists. The next ordinary request then generates `c`, violates `UNIQUE`, and
returns a 500. The regression test reproduced that failure before the retry loop was added.

**Review** returned `ACCEPT` with two optional notes. The 409 for `docs` said "already in
use", which was misleading, so it now says "alias is reserved". The other note remains open:
a generated code could one day spell `docs`, but only after hundreds of thousands of rows.

The implementation summary also pointed out that `AGENTS.md` had become wrong about codes, so
that was corrected. All 17 tests pass on consecutive runs.

## 6. What I learned

The most useful guidance was what the code does not make obvious. An agent can find the
routes itself, but "this database survives between test runs" prevents a specific mistake.
Scope matters for the same reason: each rule should appear when it can change a decision.
Guidance also goes stale like code does. One small feature made a line of `AGENTS.md` false,
so checking it belongs in the review of every change.
