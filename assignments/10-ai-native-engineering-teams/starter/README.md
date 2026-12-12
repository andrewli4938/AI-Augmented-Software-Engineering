# LLM gateway and routing

Two LLM tasks (easy: sentiment, hard: bug explanation) go through one function, `call_model`,
using **LiteLLM**. It picks a model per task, falls back on errors and timeouts, and reports
latency, tokens, and cost for every call.

## Setup
```bash
pip install -r requirements.txt
ollama pull llama3.2:1b && ollama pull llama3.2:3b     # with `ollama serve` running
python gateway_app.py
```

The defaults run locally and need no key. Settings come from the environment:

| Variable | Default | Purpose |
|---|---|---|
| `EASY_MODEL` | `ollama/llama3.2:1b` | Model for the easy task |
| `HARD_MODEL` | `ollama/llama3.2:3b` | Model for the hard task |
| `FALLBACK_MODEL` | same as `EASY_MODEL` | Used when the primary fails |
| `GATEWAY_TIMEOUT_SECONDS` | `60` | Limit for each attempt |
| `OPENAI_API_KEY`, ... | none | Needed only for hosted models. Never commit it. |

## Test and measure
```bash
pytest                        # routing and fallback, no model needed
python benchmark.py routed    # 10 inputs per task, written to results/routed.csv
python benchmark.py swapped   # the same inputs with the models swapped
```

## Files
- `gateway_app.py`: gateway, routing, and the two tasks
- `test_gateway_app.py`: tests with a fake provider
- `benchmark.py`, `results/`: the measurement and every recorded call
- `writeup.md`: results and the recommended policy
