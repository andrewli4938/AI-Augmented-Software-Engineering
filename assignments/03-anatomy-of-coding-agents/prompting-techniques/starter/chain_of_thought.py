"""Chain-of-thought — refund eligibility.

Task: given the refund policy and an order, decide YES or NO. Use chain-of-thought
so the model reasons step by step, but make the FINAL line exactly `DECISION: YES`
or `DECISION: NO` so it can be graded.

Only edit YOUR_SYSTEM_PROMPT.
Run:  python chain_of_thought.py
"""
from ollama import chat

MODEL = "llama3.1:8b"

POLICY = """Refund policy:
- Refunds allowed within 30 days of purchase.
- Item must be unused / in original condition.
- Final-sale items are never refundable.
"""

YOUR_SYSTEM_PROMPT = """You decide whether an order can be refunded under the policy below.

Reason step by step. Write one line per check, state the fact from the order, and end the line
with PASS or FAIL:
1. Time: PASS if it was bought 30 or fewer days ago, FAIL if more than 30.
2. Condition: PASS if unused or not mentioned, FAIL if used.
3. Sale type: PASS if not final sale or not mentioned, FAIL if it was a final-sale item.

If all three say PASS, the decision is YES. If any says FAIL, the decision is NO.
The last line must be exactly DECISION: YES or DECISION: NO, with nothing after it.

Example order: Bought 12 days ago, worn twice.
1. Time: 12 days is not more than 30. PASS
2. Condition: worn twice, so it is used. FAIL
3. Sale type: not mentioned. PASS
One check failed.
DECISION: NO
"""

CASES = [
    ("Bought 10 days ago, unused, not final sale.", "YES"),
    ("Bought 45 days ago, unused.", "NO"),
    ("Bought 5 days ago but it was a final-sale item.", "NO"),
]


def decide(system_prompt: str, order: str) -> str:
    resp = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt + "\n" + POLICY},
            {"role": "user", "content": order},
        ],
        options={"temperature": 0.0},
    )
    text = resp.message.content.strip()
    last = text.splitlines()[-1].upper() if text else ""
    return "YES" if "DECISION: YES" in last else "NO" if "DECISION: NO" in last else "?"


def run() -> bool:
    passed = 0
    for order, expected in CASES:
        got = decide(YOUR_SYSTEM_PROMPT, order)
        ok = got == expected
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {order!r} -> {got}, expected {expected}")
    print(f"{passed}/{len(CASES)} correct")
    return passed == len(CASES)


if __name__ == "__main__":
    run()
