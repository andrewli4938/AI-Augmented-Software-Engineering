# Week 8 writeup: Recipe Box sprint

**Agents:** Claude Code sessions started from a script (`claude -p`), each with a limited tool list.

## Part I: two agents at once

| Agent | Task | Branch | Ran | Merged in |
|---|---|---|---|---|
| A | Shopping list | `assignment-8-task-a` | 15:59:49 to 16:00:35 | `6f746f5` |
| B | Tag filter | `assignment-8-task-b` | 15:59:49 to 16:00:24 | `105e10f` |

```bash
git worktree add ../recipe-task-a -b assignment-8-task-a assignment-8-submission
git worktree add ../recipe-task-b -b assignment-8-task-b assignment-8-submission
```

**How they were kept apart**

- Each agent had its own worktree, so it also had its own files and its own `recipes.db`.
- Both were told that another agent was working, to touch only three files, and not to reformat.
- Neither could commit. Their diffs were read first, then committed and merged one at a time.

**Collisions and risks**

- Both agents changed `main.py`, `test_main.py`, and the README, but in different places, so both
  merges were clean. Agent A placed its code between existing functions on purpose, to avoid the end
  of the file where B was likely to add its own. All 14 tests passed after the second merge.
- **A clean merge did not mean a consistent design.** A ignores case ("Flour" and "flour" merge) while
  B is case-sensitive (`Breakfast` does not match `breakfast`). Neither agent could see the other's
  choice, and no test or merge conflict would reveal it. I left both as they are and noted it here.
- Both agents noticed that the README's test count would be wrong after merging, and both left it for
  the supervisor. Shared details like that need one owner.

## Part II: generator and critic

**Task:** ingredient scaling. **Rubric:** [`critic-rubric.md`](critic-rubric.md) (correctness, tests,
clarity). **Every message:** [`transcript.md`](transcript.md).

| Round | Critic | Main findings | Generator's response |
|---|---|---|---|
| 1 | REVISE | `1 1/2-inch piece` became `2 1/2-inch piece`; `2 or 3 eggs` became `4 or 3 eggs` | Matches the amount once, then checks the rest |
| 2 | REVISE | `1 cup 2 tbsp` half scaled; untested branches; about 60 lines of regex | Adopted the critic's simpler rule, added tests |
| 3 | REVISE | `1 to ten eggs` became `2 to ten eggs`; more spellings of sizes | Longer word lists |
| 4 | REVISE | `2 onions, cut in half` silently not scaled | Added an `unscaled` list to the response |
| 5 | REVISE | `80/20 ground beef` became `8 ground beef` | Limited the allowed fractions |
| 6 | | **Supervisor stepped in** (below) | Rebuilt to a written contract |
| 7 | REVISE | `2 yard licorice` was still scaled | Added the missing length words |
| 8 | **ACCEPT** | No blocking problems | |

**Why the loop was stuck.** Every finding was real, but the task never said which ingredient formats
count. The critic could always find another phrase, and the generator kept adding special cases. The
script stopped after five rounds without an acceptance.

**What changed.** I added a scaling contract to the rubric. It lists the supported formats, requires
everything else to be returned unchanged and reported in `unscaled`, and names the known limits. This
also narrowed what the critic could block on, so the final ACCEPT means "meets the contract", not
"handles any recipe". Fractions such as `1/2 cup` worked in round 5 and are now reported instead of
scaled. In exchange, the parser is much shorter, and the critic accepted it two rounds later. The
rejected version is kept in its own commit for comparison.

## Autonomy and supervision

| Agent | Allowed | Not allowed |
|---|---|---|
| Coding agents, generator | read, edit files in its own folder, run `pytest` | commit, network, other commands |
| Critic | read, run `pytest`, `git diff`, short Python probes | edit any file |

The loop ran on its own, with a limit on rounds. The supervisor wrote the prompts and rubric, read the
diffs, did every commit and merge, and changed the contract when the loop stopped converging. That
supervision was also done through a Claude Code session.

## What I learned

Worktrees solve the mechanical side of running agents in parallel, but they do not solve agreement:
two clean, tested branches still disagreed about upper and lower case. Shared decisions belong in the
prompt or the repository guidance before the agents start. The critic was valuable because it tried
inputs instead of only reading the code, and it found wrong quantities that 41 passing tests had
missed. But a loop only converges when both agents share a definition of done. Five rounds of correct
criticism made the code bigger without getting it accepted, and a short contract fixed that. A round
limit matters too, because it is the signal that the spec needs attention, not the code.
