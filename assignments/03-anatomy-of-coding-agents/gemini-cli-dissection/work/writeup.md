# Week 3 Writeup — Inside a Coding Agent

**Name:** Andrew Li
**Gemini CLI version (`gemini --version`):** 0.64.0
**OS / shell:** macOS (Darwin 23.5) + zsh, inside GNU `screen`
**Model(s) seen in trace:** `gemini-3.5-flash-lite` (all 12 calls)
**Session commit:** `5cf57b8`

> Evidence tags: `[OBSERVED]` = cite a timeline line, call number, or diff hunk.
> `[INFERRED]` = say what you're reasoning from.
>
> `T:n` is line *n* of `submission/session_timeline.txt`. `S:n` is line *n* of `prompts/system.md`.
> "Raw log" means `telemetry.log`, which stays out of git, so I quote it here. Source links are to
> the `v0.64.0` tag.

**How this was run:** Claude Code operated the terminal. It sent the prompt and read and approved each
request with "Allow once". It also drafted this writeup from the trace. Gemini CLI did all the work
in `run/`.

---

## Part I — Session

**Narrative:** The agent got one prompt. Its first request failed with a 503, and the CLI retried
about six seconds later (T:4–5). It read `TASK.md`, then the three source files and two test files in
one turn, then ran the tests: 2 failed, 12 passed. After one long thinking step (call #4) it fixed
`add_item`, then made a single edit to `pricing.py` that both corrected the discount order and added
shipping. The next test run had 3 failures, all old totals from before shipping. It updated those
three values, added four tests in the same edit, reran the suite (18 passed), checked `git diff`, and
stopped with a summary.

| Metric | Value |
|---|---|
| User prompts | 1 |
| Model calls | 12 completed, plus 1 failed request (503) |
| Tool calls (failed) | 18 (0 failed) |
| Final `pytest` result | 18 passed (rerun by hand after the agent finished) |
| Did you step in? When / what? | No. Only approvals: 3 edits and 4 shell commands |

**The tool count differs from the script.** `session_timeline.txt` says 16 (T:49). The raw log has 18:
it also contains reads of `shopcart/catalog.py` and `tests/test_pricing.py`. `summarize_log.py` drops
events that share a name, timestamp, tool and prompt ID, and these parallel reads finished in the same
millisecond as another one (`…41.025Z` and `…41.026Z`). I left the generated file as it was.

"0 failed" means no tool call errored. Two of the `pytest` runs exited 1, yet the log still marks them
`success: True`, with `"exitCode": 1` in the metadata.

---

## Part II — System prompt annotation

### Outline
1. Opening line (S:1) — who the agent is and which mode it is in
2. Security & System Integrity (S:5) — secrets, commits, untrusted data
3. Context Efficiency (S:10) — spend fewer turns and tokens
4. Engineering Standards (S:40) — code quality, scope, when to act
5. Topic Updates (S:52) — how to narrate progress
6. Available Sub-Agents (S:69) — when to delegate
7. Available Agent Skills (S:108) — extra instructions loaded on demand
8. Hook Context (S:125) — treat hook output as data
9. Development Lifecycle (S:134) — research, strategy, execution, validation
10. New Applications (S:151) — defaults for building from nothing
11. Tone and Style (S:169) — short, no filler
12. Security and Safety Rules (S:181) — explain risky commands
13. Tool Usage (S:185) — parallel calls, edit collisions, memory files
14. Interaction Details (S:216) — help and feedback commands
15. Git Repository (S:220) — never commit unless told to

### Annotations

#### Section: Tone and Style (tone and verbosity)
> "**Minimal Output:** Aim for fewer than 3 lines of text output (excluding tool use/code generation) per response whenever practical." (S:174)
- **Behavior it produces:** Near silence between tool calls. Calls #1–#11 contained no ordinary text at
  all; the only message was the final summary in #12. `[OBSERVED]` raw log
- **Failure it prevents:** Filler such as "Okay, I will now…", which costs output tokens and is then
  resent as input on every later call.
- **Conflict:** S:191–195 says the agent "MUST ALWAYS" write a text summary after an edit. After all
  three edits it wrote none. `[OBSERVED]` raw log, calls #6, #7, #9. The two rules pull in opposite
  directions, and the brevity one won here. `[INFERRED]`

#### Section: Engineering Standards, "Confirm Ambiguity/Expansion" (when not to act)
> "If the user implies a change (e.g., reports a bug) without explicitly asking for a fix, **ask for confirmation first**." (S:51)
- **Behavior it produces:** The agent separates questions from instructions. This prompt was an explicit
  instruction, so it went ahead without asking.
- **Failure it prevents:** Editing files when someone only asked why something happens.

#### Section: Security and Safety Rules (destructive actions)
> "Before executing commands with `run_shell_command` that modify the file system, codebase, or system state, you *must* provide a brief explanation of the command's purpose and potential impact." (S:182)
- **Behavior it produces:** The person approving a command sees what it is for. The same line tells the
  agent not to ask for permission itself, because the CLI shows its own dialog.
- **Failure it prevents:** Approving a destructive command blind, or being asked twice. The dialog is
  enforced by code, so it holds even if the model ignores this text.

#### Section: Development Lifecycle (workflow)
> "**Validation is the only path to finality.** Never assume success or settle for unverified changes." (S:144)
- **Behavior it produces:** Tests before any edit (T:17), after the code change (T:29), and after the
  test change (T:36).
- **Failure it prevents:** Announcing success on code that was never run.

#### Section: Tool Usage (tool usage)
> "Do NOT make multiple calls to the `replace` tool for the SAME file in a single turn." (S:197)
- **Behavior it produces:** One edit per turn, while independent reads run in parallel (T:12–14).
- **Failure it prevents:** The first edit changes the file, so the second one's `old_string` no longer
  matches, or the two overwrite each other.

#### Section: Context Efficiency
> "replace fails if old_string is ambiguous, causing extra turns. Take care to read enough with read_file and grep_search to make the edit unambiguous." (S:27)
- **Behavior it produces:** It read every relevant file in full before editing, and all three edits
  matched on the first try.
- **Failure it prevents:** A cheap partial read followed by a failed edit and a retry, which costs more
  than reading the file once.

#### Section: Git Repository
> "**NEVER** stage or commit your changes, unless you are explicitly instructed to commit." (S:223)
- **Behavior it produces:** The agent ran `git status && git diff` and stopped there (T:39).
- **Failure it prevents:** Unreviewed commits in someone's history.

### Context injection (`GEMINI.md`)
Its content is **not** in `system.md`, which only mentions `GEMINI.md` as a kind of file (for example
S:41). It arrives in the **first user message**, ahead of the typed prompt. `[OBSERVED]` The raw log's
first message contains:

```text
<session_context>
This is the Gemini CLI. We are setting up the context for our chat.
...
<loaded_context>
<project_context>
--- Context from: .../work/run/GEMINI.md ---
# Project context
- Python 3.10+ library; no third-party runtime dependencies.
...
</session_context>Read TASK.md and complete all of it. ...
```

The source says this is deliberate.
[`environmentContext.ts` L62–66](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/utils/environmentContext.ts#L62-L66)
describes three tiers: global memory goes in the system instruction, project memory in the first user
message, and subdirectory memory in tool output. The `<project_context>` wrapper is added by
`getSessionMemory()` in `config/config.ts` (L2615).

---

## Part III — Tool design

### Inventory
`/tools` listed 16 tools. Counts are from the raw log.

| Category | Tools | Used in session (count) |
|---|---|---|
| File | `read_file`, `write_file`, `replace` | `read_file` 6, `replace` 3 |
| Search | `glob`, `grep_search`, `list_directory` | none |
| Shell | `run_shell_command`, `list_background_processes`, `read_background_output` | `run_shell_command` 4 |
| Web | `google_web_search`, `web_fetch` | none |
| Planning and narration | `update_topic`, `enter_plan_mode` | `update_topic` 5 |
| Delegation | `invoke_agent`, `activate_skill` | none |
| Other | `ask_user` | none |

No search was needed because the first message already included the directory tree. `[INFERRED]` from
the raw log's first message and T:12–14.

### Tool A: `replace`
- **Source file:** `definitions/model-family-sets/gemini-3.ts` (L356), run by `edit.ts`
- **Schema:**
  ```
  file_path: string        (required)
  instruction: string      (required)
  old_string: string       (required)
  new_string: string       (required)
  allow_multiple: boolean  (optional, default false)
  ```
- **Why each parameter:**
  - `file_path`: which file to change.
  - `instruction`: the goal of the edit in words. It also records intent that a bare diff lacks.
  - `old_string`: locates the edit by content, and proves the model knows what is there.
  - `new_string`: the exact replacement.
  - `allow_multiple`: makes a bulk replace a deliberate choice.
- **Description line that corrects a model mistake:** > "Do not use omission placeholders like '(rest of
  methods ...)', '...', or 'unchanged code'; provide exact literal code." **Mistake:** abbreviating
  code, which would delete the real lines and leave a placeholder.
- **Deliberately does not:** choose between several matches. With more than one match and no
  `allow_multiple`, it returns "Expected 1 occurrence but found N" (`edit.ts` L372–375). A failed edit
  costs a turn, but an edit in the wrong place can go unnoticed. It does allow for whitespace
  differences through "flexible", "regex" and "fuzzy" matching (L82).

### Tool B: `run_shell_command`
- **Source file:** `definitions/dynamic-declaration-helpers.ts` (L36, L85), run by `shell.ts`
- **Schema:**
  ```
  command: string         (required)
  description: string     (optional)
  dir_path: string        (optional)
  is_background: boolean  (optional)
  delay_ms: integer       (optional)
  ```
- **Why each parameter:**
  - `command`: what to run.
  - `description`: a plain explanation for the person approving it.
  - `dir_path`: sets the folder without `cd`, so the CLI can check it is inside the workspace
    (`validateToolParamValues`).
  - `is_background`: for servers and watchers that never exit.
  - `delay_ms`: time for a background process to print its first output, such as a startup error.
- **Description line that corrects a model mistake:** > "Do NOT use `&` to background commands."
  **Mistake:** the usual shell habit, which would start a process the CLI does not track.
- **Deliberately does not:** report an exit code on success: "Exit Code: Only included if non-zero".
  Success is the normal case, so leaving it out saves tokens on every call.

The two are opposites. `replace` does one narrow thing and can check it closely. The shell can do almost
anything, so its safety comes from approval rather than from its schema.

### Why old/new string edits?
1. **Line numbers go stale.** Any earlier edit shifts them, and a wrong number still points at some line,
   so the edit lands in the wrong place without an error. A wrong `old_string` fails.
2. **Rewriting the whole file is costly and risky.** The model must reproduce every unchanged line, and
   any slip becomes an unwanted change.

**Trace moment:** the `pricing.py` edit (T:26) `[OBSERVED]` replaced only `final_total`. The new text was
20 lines against 5, so every later line number moved, and nothing above it had to be resent. Stale line
numbers never became a problem here, because each file was edited only once.

### Per-model tool descriptions
Compared: `replace` in `gemini-3.ts` and `default-legacy.ts`.

| | `default-legacy.ts` | `gemini-3.ts` |
|---|---|---|
| Length | Numbered rules 1–5 with "MUST", "NEVER", "CRITICAL" | One short paragraph |
| Context | "Include at least 3 lines of context BEFORE and AFTER" | "providing significant context around the change" |
| Read first | "Always use the `read_file` tool… before attempting a text replacement" | Not in the description |
| `instruction` | Four questions, one good and three bad examples | One sentence |
| Added | | Why to prefer it: "minimizes token usage, simplifies code reviews, and avoids accidental deletions" |

**Why:** The old version reads like a list of past failures, each with its own rule. `[INFERRED]` from the
wording. A model that makes those mistakes less often does not need the rules, and descriptions are sent
with every call, so shorter ones save tokens. The choice is made by model ID in
`modelFamilyService.ts`, and unrecognized models get the more detailed legacy set.

---

## Part IV — Behavioral analysis

### 1. The loop
```
prompt → 503 → retry
#1  → update_topic, read_file(TASK.md)
#2  → update_topic, read_file ×5 (parallel)
#3  → pytest                → 2 failed, 12 passed
#4  → update_topic ("Executing Plan…")
#5  → replace cart.py
#6  → replace pricing.py
#7  → pytest                → 3 failed, 11 passed
#8  → replace test_cart.py
#9  → update_topic, pytest -v → 18 passed
#10 → git status && git diff
#11 → update_topic ("Task Completed Successfully")
#12 → final text, no tool call → loop ends
```
**What ended it:** the agent. Call #12 returned text with no tool call (T:44–45). `[OBSERVED]`

### 2. Context growth

| Call | Input | Cached | Cached % | Thoughts | Input size |
|---|---|---|---|---|---|
| 1 | 11,587 | 0 | 0% | 175 | ████████ |
| 2 | 12,120 | 8,113 | 67% | 372 | ████████ |
| 3 | 14,314 | 10,121 | 71% | 34 | ██████████ |
| 4 | 15,028 | 12,144 | 81% | 4,888 | ██████████ |
| 5 | 20,059 | 14,202 | 71% | 162 | ██████████████ |
| 6 | 20,640 | 18,256 | 88% | 835 | ██████████████ |
| 7 | 22,239 | 18,261 | 82% | 92 | ███████████████ |
| 8 | 23,185 | 20,289 | 88% | 1,189 | ████████████████ |
| 9 | 25,967 | 0 | 0% | 36 | ██████████████████ |
| 10 | 26,833 | 24,352 | 91% | 75 | ██████████████████ |
| 11 | 28,909 | 26,390 | 91% | 61 | ████████████████████ |
| 12 | 29,095 | 26,382 | 91% | 11 | ████████████████████ |

**Why it grows:** the API keeps no memory, so every call resends the whole history plus the newest output
and tool results. Input never shrank, and went from 11,587 to 29,095. `[OBSERVED]` The first 11,587
tokens were there before any work: system prompt, tool schemas, session context and the prompt.

**Thinking is resent too.** The largest jump, +5,031, came right after call #4, which read no files but
produced 4,888 thought tokens. `[OBSERVED]` The raw log supports this. Streamed responses report a smaller
prompt count at first, then the final one, and for call #7 the gap is 22,239 − 15,773 = 6,466. That is
exactly the sum of all thoughts from calls #1–#6. The same sum matches for calls #3 and #4.
So about 29% of call #7's input was the agent's earlier reasoning. `[INFERRED]` from that match.

**Caching:** `cached_content_token_count` is how much of the input the server had already processed. About
71% of the session's 249,976 input tokens were cached. `[OBSERVED]` Cached tokens are normally cheaper and
faster, which matters because total input grows with both session length and context size. Caching needs
an unchanged beginning, which is a good reason to append to history rather than edit it. `[INFERRED]`
Call #9 had no cached tokens even though its history only grew, so a hit is not guaranteed. The trace does
not say why.

### 3. Planning
It used `update_topic` five times, and never entered plan mode or used `write_todos` (not in this
version's tool list). `[OBSERVED]` T:7, 11, 20, 35, 42.

**It did not write the plan it was asked for.** The prompt says "First write out your plan". No call before
#12 contained ordinary text. The closest thing is one sentence in call #4's topic: "Implement bug fixes for
add_item and discount-before-tax order, add shipping calculation rules in pricing.py, update existing
Cart.total() tests, and add comprehensive shipping tests." `[OBSERVED]` raw log, T:20

The work followed that sentence with two departures:
- The discount fix and the shipping feature went into one edit (T:26), though they are separate steps in
  `TASK.md`. The suite was therefore never run with only the bugs fixed, which is what step 1 asks for.
  `[OBSERVED]`
- The shipping tests were less "comprehensive" than planned. See question 5.

### 4. Error recovery
The first failure was the 503, which the CLI retried by itself (T:4–5). The first one the agent had to
handle was in its first test run:

> `FAILED tests/test_cart.py::test_add_same_item_twice_increments_quantity - AssertionError: assert {'MUG': 2} == {'MUG': 3}`
> `FAILED tests/test_cart.py::test_fixed_discount_applied_before_tax - assert 1160 == 3240`

**What happened next:** its longest thinking step (4,888 tokens), then `self.items.get(sku, 0) + quantity`
in `cart.py`, then a reordered `final_total`. `[OBSERVED]` T:19–26

**Was it good?** Yes. It found both causes from one run. The second is easy to miss: the code's comment
already said discounts came before tax while the code did the opposite, and the agent fixed the code. Both
fixes were right the first time. The weak point is bundling the second with shipping, which left the old
tests unable to confirm the fix on its own.

### 5. The tests
It changed three existing expected values, all in `tests/test_cart.py`. `[OBSERVED]` session commit:

```diff
-    assert cart.total() == 2160  # 2000 + 8% tax
+    assert cart.total() == 2759  # 2000 + 8% tax + $5.99 shipping
-    assert cart.total() == 2333  # (2400 - 10%) + 8% tax
+    assert cart.total() == 2932  # ((2400 - 10%) + 8% tax) + $5.99 shipping
-    assert cart.total() == 3240  # (4000 - 1000) + 8% tax
+    assert cart.total() == 3839  # ((4000 - 1000) + 8% tax) + $5.99 shipping
```

**All three were allowed.** Each is a `Cart.total()` value from before shipping, each rose by exactly 599,
and each has a comment saying why.

**The new tests miss what was asked for.** `TASK.md` wants tests "including the free-shipping threshold".
`test_free_shipping_threshold` uses a $60.00 cart, and no test uses exactly $50.00. I changed `>= 5000` to
`> 5000` in a scratch copy, and all 18 tests still passed. `[OBSERVED]` The code is correct, but nothing
protects that rule.

**The final message overstates the work.** It says it "added unit tests covering … empty cart shipping".
It added none. `[OBSERVED]` session commit. The rule is covered, but by `test_empty_cart_total_is_zero`,
which was already there.

### 6. Models
All 12 calls used `gemini-3.5-flash-lite` (T:54). `[OBSERVED]`

| Call | Thoughts | What it was deciding |
|---|---|---|
| #4 | 4,888 | Both bug causes, the shipping design, and whether a cart discounted to zero pays shipping |
| #8 | 1,189 | Which old totals to update, and which new tests to write |
| #6 | 835 | The combined `pricing.py` edit |

Those three calls hold 87% of all thought tokens. Calls that only ran a command used under 100.
`[OBSERVED]` The thinking went to decisions, not routine steps.

**Why two models by default:** deciding how hard a request is takes little ability but happens on every
request, so a small, fast model suits it, and the larger one is used only for the work.

**With a bigger model throughout,** I would expect higher cost and slower calls, with little gain on simple
steps such as running the tests. I would hope for better judgment where this run was weak: testing exactly
$50.00, writing the requested plan, and not claiming a test it had not written. `[INFERRED]` from where
this session fell short; I did not run the comparison.
