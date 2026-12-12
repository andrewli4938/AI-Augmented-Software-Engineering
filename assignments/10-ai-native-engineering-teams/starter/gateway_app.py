"""AI-Native Teams: LLM gateway with task-aware routing and a fallback (Week 10).

Two tasks of different difficulty go through ONE function, `call_model`, so models can be
swapped, measured, and protected in one place. LiteLLM gives every provider the same API.

Setup:
    pip install -r requirements.txt
    ollama pull llama3.2:1b && ollama pull llama3.2:3b
Run:
    python gateway_app.py

The defaults are local and need no key. To use a hosted model, set its id and its provider's
key in the environment, never in this file:
    export OPENAI_API_KEY=...
    export HARD_MODEL=gpt-4o-mini
"""
import logging
import os
import time
from dataclasses import dataclass

import litellm

EASY_MODEL = os.environ.get("EASY_MODEL", "ollama/llama3.2:1b")  # small and fast
HARD_MODEL = os.environ.get("HARD_MODEL", "ollama/llama3.2:3b")  # stronger
# A light model, so it still answers when the strong one is too slow or does not fit in memory.
FALLBACK_MODEL = os.environ.get("FALLBACK_MODEL", EASY_MODEL)
TIMEOUT_SECONDS = float(os.environ.get("GATEWAY_TIMEOUT_SECONDS", "60"))
MAX_TOKENS = 200  # caps the cost of any single reply

ROUTES = {"easy": EASY_MODEL, "hard": HARD_MODEL}

log = logging.getLogger("gateway")
litellm.suppress_debug_info = True  # keep LiteLLM's help banner out of our logs


@dataclass(frozen=True)
class CallResult:
    text: str
    model: str  # the model that answered, which may be the fallback
    latency_s: float  # includes any time lost on a failed primary
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    used_fallback: bool


def _complete(model: str, prompt: str):
    return litellm.completion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        timeout=TIMEOUT_SECONDS,
        max_tokens=MAX_TOKENS,
        temperature=0,
        num_retries=0,  # failover is handled in call_model, so attempts stay at two
    )


def _cost(model: str, response) -> float:
    if model.startswith("ollama"):
        return 0.0  # runs on our own hardware
    return litellm.completion_cost(completion_response=response, model=model)


def backup_for(model: str) -> str:
    """FALLBACK_MODEL, or HARD_MODEL when the call that failed was to FALLBACK_MODEL itself."""
    return FALLBACK_MODEL if model != FALLBACK_MODEL else HARD_MODEL


def call_model(model: str, prompt: str) -> CallResult:
    """Single choke point for all model calls: log, measure, and fall back here.

    Makes at most two attempts: `model`, then its backup. There is no recursion, so it cannot
    loop. If the backup fails too, or is the same model, the error is raised.
    """
    started = time.perf_counter()
    used = model
    try:
        response = _complete(model, prompt)
    except Exception as exc:  # any provider error or timeout should trigger the fallback
        used = backup_for(model)
        if used == model:
            raise
        log.warning("%s failed (%s); trying %s", model, type(exc).__name__, used)
        response = _complete(used, prompt)

    result = CallResult(
        text=(response.choices[0].message.content or "").strip(),
        model=used,
        latency_s=time.perf_counter() - started,
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
        cost_usd=_cost(used, response),
        used_fallback=used != model,
    )
    log.info(
        "model=%s latency=%.2fs tokens=%d+%d cost=$%.6f fallback=%s",
        result.model, result.latency_s, result.prompt_tokens, result.completion_tokens,
        result.cost_usd, result.used_fallback,
    )
    return result


def route(task: str, prompt: str) -> CallResult:
    """Send the easy task to EASY_MODEL and the hard task to HARD_MODEL."""
    if task not in ROUTES:
        raise ValueError(f"unknown task {task!r}; expected one of {sorted(ROUTES)}")
    return call_model(ROUTES[task], prompt)


# --- The two tasks -----------------------------------------------------------------
def sentiment_prompt(review: str) -> str:
    return f"Reply with one word (positive/negative/neutral): {review}"


def bug_prompt(code: str) -> str:
    return f"Explain the bug in this code and suggest a fix:\n{code}"


def classify_sentiment(review: str) -> str:  # EASY
    return route("easy", sentiment_prompt(review)).text


def explain_bug(code: str) -> str:  # HARD
    return route("hard", bug_prompt(code)).text


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    log.setLevel(logging.INFO)
    print(classify_sentiment("This product totally changed my morning routine!"))
    print(explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"))
