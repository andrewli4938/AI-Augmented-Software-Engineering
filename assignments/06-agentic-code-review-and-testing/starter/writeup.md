# Week 6 writeup: code review and testing

Andrew Li. Implementation agent: Claude Code. AI reviewer: CodeRabbit.

## The two features

| Task (`docs/TASKS.md`) | PR | Feature commit | Fixes after review |
|---|---|---|---|
| 2. Validation | [#439](https://github.com/scottyUX/AI-Augmented-Software-Engineering/pull/439) | `d948b53` | `a30f141`, `05fe26e` |
| 1. Streak | [#440](https://github.com/scottyUX/AI-Augmented-Software-Engineering/pull/440) | `fb0a0cf` | `429c6c7`, `e0cafbd` |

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

## Review comments

Both passes were done with Claude Code. Andrew did not do a separate line-by-line review by hand.

### First pass, before the PRs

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

### Second pass, after CodeRabbit

This pass sent unusual requests to the running endpoints as well as reading the diff.

| PR | Request | Result | Outcome |
|---|---|---|---|
| #440 | `GET /habits/100000000000000000000/streak` | 500 error | Fixed: 422, with a test |
| #439 | The same id on the check-in routes | 500 error, already in the starter | Fixed: 422, with a test |
| #439 | A habit named with one zero-width space | Saved, though it looks blank | Fixed: 422, with a test |
| #439 | A 100,000-character name | Saved | Left alone: the task sets no limit |
| #439 | A check-in for 2999, or two on one day | Both saved | Left alone: the streak ignores both |
| #440 | An unknown habit | Streak returns 404, `/checkins` returns `[]` | Left alone: `/checkins` came with the starter |

The new tests fail on the code CodeRabbit reviewed and pass now.

## Comparison with CodeRabbit

| PR | First pass | CodeRabbit | Second pass |
|---|---|---|---|
| #439 | 2 fixes | "No actionable comments" | 2 fixes, 2 notes |
| #440 | 1 fix, 2 limits noted | "No actionable comments" | 1 fix, 1 note |

This compares two AI reviewers rather than a person and an AI. CodeRabbit saw the code after the first
pass, so only the second pass is a fair comparison: those problems were there when it reviewed.

**Where CodeRabbit was better:** it summarized each PR accurately without being prompted. For #440
it described the 404, the backward count, and which cases the tests cover, and it noted that the
SQL reformatting did not change behavior. That is useful to someone opening the PR cold.

**Where it was worse:** it missed a request that crashes the new streak endpoint, and a blank-looking name
that gets past the new validation, which is what that PR was meant to stop. It also did not mention the
time zone limit in #440, though the PR description already did. It hit a rate limit on #440, and the
review only ran after being asked again an hour later.

## What you learned

The guardrails and the reviews caught different things. `check.sh` passed on code that stored untrimmed
names and crashed on a huge id, because no test covered those cases, while formatting and unused imports
never needed a reviewer. A clean AI review meant less than it seemed to: "no actionable comments" came back
on code that still had a crash in it. What found the crash was running the code with strange input, not
reading it again. I would trust an AI review to summarize a change and give a second look, but not to
approve it alone.
