---
name: implement-feature
description: Implement one task from docs/TASKS.md in this repository, test first. Use when asked to build, add, or complete a backlog feature.
argument-hint: "[task number or name]"
---

# Implement a feature

Task: $ARGUMENTS

If no task was given, ask which item in `docs/TASKS.md` to implement. Do one task only.

1. **Read** the task in `docs/TASKS.md`, then `AGENTS.md`.
2. **Inspect** the related code in `main.py` and the existing tests in `test_main.py`.
3. **State** the expected behavior (inputs, outputs, status codes, edge cases) and the
   files you will change. If the task is ambiguous, say which reading you chose and why.
4. **Add a failing test** for the behavior, run it, and confirm that it fails because the
   feature is missing, not because of a typo or a setup error.
5. **Implement** the smallest change that satisfies the task. No unrelated refactoring.
6. **Run `pytest`** twice. The second run catches tests that depend on an empty database.
   Fix the code, not the assertion, unless the assertion contradicts the task.
7. **Summarize**: what changed, which tests cover it, and any remaining risks.
