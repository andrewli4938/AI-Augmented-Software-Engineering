"""Run 10 inputs per task and write every call to results/*.csv.

    python benchmark.py routed   # the routing policy: easy -> EASY_MODEL, hard -> HARD_MODEL
    python benchmark.py swapped  # the opposite models, to see what routing gains or loses

Each model gets one unrecorded warm-up call, so load time does not distort its first row.
"""
import csv
import sys
from pathlib import Path
from statistics import mean, median

import gateway_app as gw

REVIEWS = [  # (review, expected label)
    ("This product totally changed my morning routine!", "positive"),
    ("Broke after two days and support never replied.", "negative"),
    ("It arrived on Tuesday in a brown box.", "neutral"),
    ("Best headphones I have owned, worth every cent.", "positive"),
    ("The zipper jams constantly. Very disappointed.", "negative"),
    ("The manual is 12 pages long and printed in English.", "neutral"),
    ("Not bad at all, I would buy it again.", "positive"),
    ("I wanted to love it, but it leaks everywhere.", "negative"),
    ("Great, another charger that dies in a week.", "negative"),
    ("The blue version is slightly darker than the green one.", "neutral"),
]

SNIPPETS = [  # (code, the bug a good answer must name)
    ("def avg(xs): return sum(xs) / len(xs)", "empty list divides by zero"),
    ("def add(item, items=[]):\n    items.append(item)\n    return items", "mutable default argument"),
    ("def last(xs): return xs[len(xs)]", "index out of range, needs len - 1"),
    ("for x in xs:\n    if x < 0: xs.remove(x)", "list changed while iterating, skips items"),
    ("if user.name is 'admin': grant()", "identity check instead of =="),
    ("fs = [lambda: i for i in range(3)]\nprint([f() for f in fs])", "late binding, all return 2"),
    ("def is_even(n):\n    if n % 2 == 0: True\n    else: False", "missing return, gives None"),
    ("total = 0.1 + 0.2\nif total == 0.3: pay()", "float equality"),
    ("try:\n    save()\nexcept:\n    pass", "bare except hides errors"),
    ("query = f\"SELECT * FROM users WHERE name = '{name}'\"", "SQL injection"),
]


def run(mode: str) -> None:
    models = {"easy": gw.EASY_MODEL, "hard": gw.HARD_MODEL}
    if mode == "swapped":
        models = {"easy": gw.HARD_MODEL, "hard": gw.EASY_MODEL}
    tasks = {
        "easy": [(gw.sentiment_prompt(text), want) for text, want in REVIEWS],
        "hard": [(gw.bug_prompt(code), want) for code, want in SNIPPETS],
    }
    rows = []
    for task, inputs in tasks.items():
        gw.call_model(models[task], "Say ok.")
        for number, (prompt, want) in enumerate(inputs, 1):
            r = gw.call_model(models[task], prompt)
            rows.append(
                {
                    "task": task, "input": number, "model": r.model, "fallback": r.used_fallback,
                    "latency_s": round(r.latency_s, 2), "prompt_tokens": r.prompt_tokens,
                    "completion_tokens": r.completion_tokens, "cost_usd": r.cost_usd,
                    "expected": want, "output": r.text,
                }
            )
            print(task, number, r.model, f"{r.latency_s:.2f}s", repr(r.text[:60]), flush=True)

    out = Path(__file__).parent / "results" / f"{mode}.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    for task in tasks:
        mine = [r for r in rows if r["task"] == task]
        seconds = [r["latency_s"] for r in mine]
        print(
            f"{task}: n={len(mine)} mean={mean(seconds):.2f}s median={median(seconds):.2f}s "
            f"max={max(seconds):.2f}s tokens={sum(r['prompt_tokens'] for r in mine)}"
            f"+{sum(r['completion_tokens'] for r in mine)} "
            f"cost=${sum(r['cost_usd'] for r in mine):.6f} "
            f"fallbacks={sum(r['fallback'] for r in mine)}"
        )


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("routed", "swapped"):
        sys.exit(__doc__)
    run(sys.argv[1])
