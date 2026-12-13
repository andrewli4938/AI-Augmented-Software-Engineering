# Week 6 writeup: code review and testing

Andrew Li. Implementation agent: Claude Code. AI reviewer: CodeRabbit.

## The two features

| Task (`docs/TASKS.md`) | PR | Feature commit | Fixes after review |
|---|---|---|---|
| 2. Validation | [#439](https://github.com/scottyUX/AI-Augmented-Software-Engineering/pull/439) | `d948b53` | `a30f141` |
| 1. Streak | [#440](https://github.com/scottyUX/AI-Augmented-Software-Engineering/pull/440) | `fb0a0cf` | `429c6c7` |

Each was a one-shot prompt: "Implement task 2 (Validation) from docs/TASKS.md with tests. Run
./check.sh until it passes. Do not commit." The streak prompt was the same with task 1.

Both branches start from this one, which holds only the guardrails. They edit the same parts of
`main.py` and `test_main.py`, so whichever merges second will need a small conflict resolved.

## Guardrails

`pip install -r requirements-dev.txt`, then `./check.sh`. It stops at the first failure and exits
non-zero. I broke the code on purpose to confirm each step:

| Step | Catches | Tried with | Exit code |
|---|---|---|---|
| `ruff check .` | unused imports, likely bugs | an unused import | 1 |
| `black --check .` | inconsistent formatting | badly formatted code | 1 |
| `pytest -q` | broken behavior | a failing test | 1 |
| all three | | clean code | 0 |

The script is run by hand. Nothing runs it automatically on a PR yet.

The starter code was not formatted with black, so both agents reformatted it along with their
feature. I moved that into its own commit (`8a0f2bd`) to keep the feature diffs readable.

## Review before the PRs

This pass over each diff was done with Claude Code, not by hand.

**Validation**
- Blank names were rejected, but `"  Read  "` was stored with its spaces. Fixed, with a test.
- The README did not mention the new 422 responses. Fixed.
- `date.fromisoformat` also accepts `20260922`, which would break sorting by text. The agent had
  already handled this.

**Streak**
- The README did not say the streak is 0 until today is checked in. Fixed.
- "Today" is the server's date, so it can be wrong for a user in another time zone. Documented,
  not changed.
- A malformed day such as `2026-9-2` never counts. The validation PR prevents new ones.

### Andrew's own line-by-line review

_Not added yet._

## Comparison with CodeRabbit

| PR | Pre-PR review | CodeRabbit |
|---|---|---|
| #439 | 2 fixes, 1 check that was already handled | "No actionable comments" |
| #440 | 1 fix, 2 limits noted | "No actionable comments" |

CodeRabbit reviewed the PRs after the fixes above were in, so it had no chance to find those
problems. This comparison cannot show whether it would have.

**Where CodeRabbit was better:** it summarized each PR accurately without being prompted. For #440
it described the 404, the backward count, and which cases the tests cover, and it noted that the
SQL reformatting did not change behavior. That is useful to someone opening the PR cold.

**Where it was worse:** it raised no concern about the time zone limit in #440, which is the
weakest part of that design. The PR description already states it, so it may have been treated as
known. It also hit a rate limit on #440, and the review only ran after I asked again an hour later.

## What you learned

The guardrails and the reviews caught different things. `check.sh` passed on code that stored
untrimmed names, because no test covered that case, while formatting and unused imports never
needed a reviewer. A clean AI review told me less than I expected: "no actionable comments" does
not say what was checked. I would trust an AI review to summarize a change and give a second look,
but not to approve it alone. Next time I would open the PR before fixing anything, so that both
reviews see the same code.
