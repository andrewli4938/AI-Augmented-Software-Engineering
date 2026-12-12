# Week 10 writeup: gateway, routing, and cost

## 1. Routing and fallback

| Task | Primary | Backup |
|---|---|---|
| Easy: sentiment | `ollama/llama3.2:1b` | `ollama/llama3.2:3b` |
| Hard: bug explanation | `ollama/llama3.2:3b` | `ollama/llama3.2:1b` |

- Every call goes through `call_model`, which makes **at most two attempts**: the primary, then
  its backup. There is no recursion or retry loop. If both fail, the error is raised.
- A model is never its own backup. `FALLBACK_MODEL` covers the strong model, and the strong model
  covers `FALLBACK_MODEL`.
- Each attempt has a 60 second timeout, and replies are capped at 200 tokens.
- Model ids and keys come from environment variables. Nothing secret is in the repository.

**The first version used a third model, `qwen2.5:3b`, as the fallback.** When the strong model timed
out during a benchmark, the fallback had to load 2 GB into memory that was already full, and it
timed out too. A fallback has to survive whatever broke the primary, so it is now the lightest model.

Both failure types were then triggered for real:

```text
ollama/not-installed failed (NotFoundError); trying ollama/llama3.2:1b
model=ollama/llama3.2:1b latency=16.42s tokens=52+200 cost=$0.000000 fallback=True

ollama/llama3.2:3b failed (Timeout); trying ollama/llama3.2:1b        (timeout set to 20 s)
model=ollama/llama3.2:1b latency=34.59s tokens=52+200 cost=$0.000000 fallback=True
```

The second call took 34.59 s because the caller waits for the timeout first. With an 8 second
limit the backup also ran out of time, so the timeout must leave room for the slower of the two.

## 2. Results

Ten inputs per task on an 8 GB M2 MacBook Air with other apps open. Every call is in
`results/*.csv`. Both models are local, so the cost per request is $0.

**The 20 routed runs**

| Route | Model | Mean latency | Median | Max | Tokens in + out | Cost per request | Correct |
|---|---|---|---|---|---|---|---|
| Easy | 1B | 0.50 s | 0.51 s | 0.75 s | 490 + 27 | $0 | 7/10 |
| Hard | 3B | 33.16 s | 31.05 s | 44.76 s | 553 + 1976 | $0 | 8/10 |

**The same inputs with the models swapped**

| Task | Model | Mean latency | Median | Max | Tokens in + out | Cost per request | Correct |
|---|---|---|---|---|---|---|---|
| Easy | 3B | 0.49 s | 0.45 s | 0.83 s | 490 + 25 | $0 | 10/10 |
| Hard | 1B | 13.70 s | 13.54 s | 15.91 s | 553 + 1984 | $0 | 4/10 |

Sentiment was checked against labels written before the run. For bug explanations, "correct" means
the answer names the real bug. That was judged by reading each one, so it is less objective.

- **Easy:** the 1B model missed all three neutral reviews and called each one negative. It was no
  faster, because the reply is only two or three tokens.
- **Hard:** the 1B model was more than twice as fast but wrong more often than right. For the SQL
  injection snippet it claimed f-strings escape quotes and suggested `str.format()`, which is just
  as vulnerable. The 3B model got that one right. Its two misses were the missing `return` and the
  float comparison, which it answered as if the code were JavaScript.

## 3. Recommended policy

1. **Hard task: always the strong model.** The small model's mistakes are confident and sometimes
   unsafe. Use it only as the fallback.
2. **Easy task: use a cheaper model only after it passes a labelled test**, for example 9 of 10. The
   1B model fails at 7 of 10, so here I would set `EASY_MODEL` to the 3B model, which costs the same
   and is just as fast. A longer prompt with examples made the 1B model worse (0 of 10: it began
   listing classifications instead of answering), so it needs a different small model, not more
   prompt.

**Projected savings.** Local models cost nothing per call, so the saving only appears with hosted
models. This projection applies list prices from LiteLLM's table (`gpt-4o` at $2.50 in and $10 out
per million tokens, `gpt-4o-mini` at $0.15 and $0.60) to the token counts measured above. Those
models were not run, and real token counts would differ.

| Share of easy requests | Always strong, per 1,000 requests | Routed, per 1,000 requests | Saving |
|---|---|---|---|
| 50% (this benchmark) | $1.13 | $1.06 | 6% |
| 80% | $0.54 | $0.43 | 21% |
| 95% | $0.25 | $0.11 | 54% |

The saving depends on the traffic mix. An easy request costs about 14 times less than a hard one
even on the strong model, because its reply is so short. At a 50/50 mix, limiting the length of hard
answers would save more than routing does.

## 4. What I learned

A gateway turns "which model should we use?" from an opinion into a measurement. With one choke
point, adding latency, token, and cost records took a few lines, and swapping models took one
setting. The measurements contradicted the obvious policy: the small model was no faster on the easy
task and was wrong on a whole category, which a quick demo would not have shown. The fallback needed
the same care as any other infrastructure, because the first one shared the primary's point of
failure. A team should own the routing table, the labelled test set, and the timeouts together, since
changing one without the others can quietly lower quality.
