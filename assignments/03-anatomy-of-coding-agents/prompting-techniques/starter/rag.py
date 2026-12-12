"""RAG — policy-grounded answers.

Task: answer a customer question using ONLY the retrieved help-center text. If the
answer isn't in the docs, the model must say it doesn't know (don't hallucinate).

Fill in YOUR_SYSTEM_PROMPT and YOUR_RETRIEVER.
Run:  python rag.py
"""
import os
import re

from ollama import chat

MODEL = "llama3.1:8b"
DATA = os.path.join(os.path.dirname(__file__), "data", "help_center.txt")


def load_chunks() -> list[str]:
    with open(DATA, encoding="utf-8") as f:
        # one chunk per non-empty line
        return [line.strip() for line in f if line.strip()]


STOP_WORDS = set(
    "a an and are at by can do does for from how i in is it long may me my of on or our the to "
    "up we what when where which who why will with you your".split()
)


def keywords(text: str) -> set[str]:
    """Lowercase words without stop words, cut to 6 letters as a crude stemmer.

    The cut makes "internationally" match "international" and "returned" match "returns".
    """
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w[:6].removesuffix("s") for w in words if w not in STOP_WORDS}


def YOUR_RETRIEVER(question: str, chunks: list[str], k: int = 3) -> list[str]:
    """Return up to k chunks that share a keyword with the question, best match first."""
    wanted = keywords(question)
    scored = [(len(wanted & keywords(chunk)), chunk) for chunk in chunks]
    scored.sort(key=lambda pair: pair[0], reverse=True)  # stable: ties keep document order
    return [chunk for score, chunk in scored[:k] if score > 0]


YOUR_SYSTEM_PROMPT = """You answer customer questions for an online store.
Use only the facts in the Context section of the message. Do not use outside knowledge, and do
not guess. Answer in one or two sentences and keep specific numbers from the context.

If the context is empty or does not contain the answer, reply with exactly this sentence:
I'm sorry, I don't know. Please contact our support team.
"""

CASES = [
    ("How long do I have to return an item?", ["30 days"]),
    ("Do you ship internationally?", ["international"]),
    ("What's your CEO's home address?", ["don't know", "do not know", "not sure", "cannot"]),
]


def answer(question: str) -> str:
    context = "\n".join(YOUR_RETRIEVER(question, load_chunks()))
    resp = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": YOUR_SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
        options={"temperature": 0.0},
    )
    return resp.message.content.strip().lower()


def run() -> bool:
    passed = 0
    for question, needles in CASES:
        got = answer(question)
        ok = any(n.lower() in got for n in needles)
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {question!r} -> {got[:80]!r}")
    print(f"{passed}/{len(CASES)} correct")
    return passed == len(CASES)


if __name__ == "__main__":
    run()
