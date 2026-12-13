# Week 3 writeup: the support-desk assistant

> **Results below are from `llama3.1:8b`.** That model does not fit in memory on an 8 GB Mac, so the
> prompts were written against `llama3.2:3b` and the final files were then run, unchanged, on
> `llama3.1:8b` in [GitHub Actions](https://github.com/andrewli4938/AI-Augmented-Software-Engineering/actions/runs/49171600065).
> They passed the first time.

| Technique | Starter (empty prompt) | Final prompt |
|---|---|---|
| K-shot | 0/4 | 4/4 |
| Chain of thought | 0/3 | 3/3, plus 6/6 extra cases |
| Tool calling | pass | pass |
| RAG | 2/3 | 3/3, grounded in the help center |

## 1. K-shot: `k_shot_prompting.py`

**Final prompt**

```text
Classify the customer's message for an online store's support desk.
Reply with exactly one label, in lowercase, and nothing else:
billing, shipping, returns, technical, other

billing: charges, invoices, payment methods
shipping: delivery, tracking, late or lost packages
returns: sending an item back, exchanges, refunds for returned items
technical: problems with the website or app
other: anything else

Message: Why is there a fee on my invoice that I don't recognize?
Label: billing

Message: The tracking page hasn't updated since Monday.
Label: shipping

Message: These jeans don't fit. How do I exchange them?
Label: returns

Message: I can't log in. The page just goes blank.
Label: technical

Message: Do you have any job openings?
Label: other
```

**Input:** `I want to send the shoes back for a refund.`
**Output:** `returns` (the starter replied with a long list of questions about the order)

**What I learned:** the model could already tell the topics apart. The examples mainly taught it the
output format, which is what the check needs. None of them repeat a graded message.

## 2. Chain of thought: `chain_of_thought.py`

**Final prompt**

```text
You decide whether an order can be refunded under the policy below.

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
```

**Input:** `Bought 10 days ago, unused, not final sale.`
**Output**

```text
1. Time: 10 days is not more than 30. PASS
2. Condition: unused, so it is as expected. PASS
3. Sale type: not final sale. PASS
DECISION: YES
```

**What I learned:** steps only help if they all point the same way. The first version asked "is it a
final-sale item?", the 3B model correctly answered "NO", and then counted that as a failed check and
refused a valid refund. The written reasoning is what made the mistake visible. Changing every check
to PASS or FAIL fixed it. Six more orders, including exactly 30 and 31 days, were also correct.

## 3. Tool calling: `tool_calling.py`

**Final prompt**

```text
You are a support assistant for an online store.
You cannot see order information yourself. When a customer asks about an order and gives its
number, call get_order_status with that number before you answer. Never guess a status.
```

- **Tool description:** "Look up the current status of one customer order, such as whether it has
  shipped and when it will arrive. Call this whenever the customer asks about an order and gives its
  number."
- **`order_id`:** "The order number, digits only, for example 1234."

**Input:** `Hi, can you check on order 4412 for me?`
**Output:** `get_order_status(order_id="4412")`, which returns `shipped, arriving Friday`

**What I learned:** the model called the tool even with empty descriptions, because the function and
parameter names already explained it. Clear names do much of the work. The descriptions add the parts
that names cannot, such as when to call it and that guessing is not allowed. The check stops at the
tool call, so it does not test the final reply.

## 4. RAG: `rag.py`

**Final prompt**

```text
You answer customer questions for an online store.
Use only the facts in the Context section of the message. Do not use outside knowledge, and do
not guess. Answer in one or two sentences and keep specific numbers from the context.

If the context is empty or does not contain the answer, reply with exactly this sentence:
I'm sorry, I don't know. Please contact our support team.
```

**Retriever:** scores each line by the keywords it shares with the question, ignoring common words, and
returns the best three. Words are cut to six letters so that "internationally" matches "international".

**Input:** `Do you ship internationally?`
**Output:** `Yes, we offer international shipping to most countries.`

**Input:** `What's your CEO's home address?` (the retriever returns nothing)
**Output:** `I'm sorry, I don't know. Please contact our support team.`

**What I learned:** passing a check is not the same as being right. With no prompt and no context, the
starter still passed two of three checks on the 8B model. Asked how long returns take, it said the policy
"varies depending on the store or website". That is not this store's policy, but it passed because the
check only looks for "30 days" somewhere in the reply. The 3B model passed the
shipping check by inventing "over 220 countries". Retrieval, and the rule to use only the context, are what
made the answers true.

## Closing: what I learned

LLMs are good at structured tasks because the structure narrows what a good answer can look like: a
label from a list, a fixed last line, or a function with one named argument. In each exercise the model
already had most of the ability, and the prompt supplied the shape. They need scaffolding where the
answer depends on something they cannot see or tend to skip: facts about this store, the status of an
order, or the steps between a policy and a decision. They also need it to say "I don't know", because
without it a confident invented answer looks just like a correct one. That applies to the tests too,
since a simple keyword check accepted an answer that was made up.
