# Test Case Generator Agent — Ollama Exercise

Learn the fundamentals of building an AI agent locally using Ollama,
through a practical QA automation use case.

---

## What You'll Build

An agent that takes an **HTML page** + a **JSON action sequence** (the happy path)
and generates structured test cases — covering happy path, negative, boundary,
and edge-case scenarios.

The project has two versions, meant to be done in order:

| File | What it teaches |
|---|---|
| `src/agent.py` | Single-call LLM usage — prompt engineering, structured output |
| `src/agent_multistep.py` | Agent loop — break a task into reasoning steps, chain them |

---

## Setup (10 minutes)

### 1. Install Ollama

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh

# Or download from https://ollama.com/download
```

### 2. Pull a model

```bash
# Recommended starter — small and capable
ollama pull llama3.2

# Optional: try others later for comparison
ollama pull mistral
ollama pull phi3
```

### 3. Install the Python client

```bash
pip install ollama
```

### 4. Verify everything works

```bash
ollama run llama3.2 "Say hello in JSON format"
```

You should get a JSON response. If not, make sure `ollama serve` is running.

---

## Exercise 1 — Single-Call Agent

**Goal:** Understand prompt engineering and structured output from a local LLM.

```bash
cd test-case-generator
python src/agent.py
```

This runs the simple version: one system prompt + one user message → JSON test cases.

### Things to try

1. **Read the code** — open `src/agent.py` and understand the three parts:
   load inputs → build prompt → call model → parse output.

2. **Change the model** — run with different models and compare quality:
   ```bash
   python src/agent.py samples/registration.html samples/actions.json mistral
   python src/agent.py samples/registration.html samples/actions.json phi3
   ```

3. **Tweak the temperature** — in the `generate_test_cases` function,
   try `temperature: 0.1` (very deterministic) vs `0.8` (more creative).
   Which produces better test cases?

4. **Edit the system prompt** — add a rule like
   "Include at least 2 security-focused tests (XSS, SQL injection)"
   and see how the output changes.

5. **Try your own HTML** — replace `registration.html` with any form
   you're working on and write a matching `actions.json`.

---

## Exercise 2 — Multi-Step Agent

**Goal:** Learn the agent loop pattern — break a task into steps where
each step's output feeds the next.

```bash
python src/agent_multistep.py
```

This version makes **4 sequential LLM calls**:

```
  ANALYZE  →  PLAN  →  GENERATE  →  VALIDATE
     │          │          │            │
     │          │          │            └─ self-review for gaps
     │          │          └────────────── produce JSON test cases
     │          └───────────────────────── decide what to test
     └──────────────────────────────────── extract fields & rules
```

### Things to try

1. **Compare outputs** — run both `agent.py` and `agent_multistep.py` on the
   same input. Does the multi-step version produce better coverage?

2. **Inspect intermediate outputs** — add `print(analysis)` after step 1
   and `print(plan)` after step 2 to see what the model "thinks" before
   generating tests. This is the key insight: agents reason in steps.

3. **Add a step** — insert a new step between PLAN and GENERATE that
   asks the model to prioritize the plan (mark tests as P0/P1/P2).
   Then modify the GENERATE prompt to produce P0 tests first.

4. **Make it iterative** — after the VALIDATE step, if the review mentions
   missing scenarios, feed that feedback back into GENERATE and run it
   again. This is how real agents self-correct.

---

## Exercise 3 — Extend It (Challenges)

These are open-ended challenges to deepen your understanding:

### Challenge A: Add a "tool" to the agent

Real agents use tools. Add a function that the agent can "call":

```python
def count_required_fields(html: str) -> int:
    """Count fields with the 'required' attribute."""
    from html.parser import HTMLParser
    # ... implement this ...
```

Then modify the ANALYZE step's prompt to say:
"There are {n} required fields in this form."
This grounds the model's reasoning in actual data.

### Challenge B: Output Playwright test code

Add a STEP 5 that takes the generated test cases and converts them
into runnable Playwright (Python) test code. The prompt should
produce a `.py` file that you can actually execute.

### Challenge C: Batch processing

Modify the agent to process a folder of HTML files + their matching
action JSONs, generating a test suite for an entire application.

### Challenge D: Streaming output

Replace `ollama.chat()` with `ollama.chat(stream=True)` and print
tokens as they arrive. This teaches you about streaming — essential
for building responsive agent UIs.

```python
stream = ollama.chat(model=model, messages=messages, stream=True)
for chunk in stream:
    print(chunk["message"]["content"], end="", flush=True)
```

---

## Key Concepts You're Learning

| Concept | Where you see it |
|---|---|
| **Prompt engineering** | The SYSTEM_PROMPT in agent.py — structure matters |
| **Structured output** | Asking the LLM to return JSON, then parsing it |
| **Agent loop** | The 4-step chain in agent_multistep.py |
| **Grounding** | Feeding real HTML into the prompt so the model reasons about actual constraints |
| **Self-reflection** | Step 4 (VALIDATE) — the model reviews its own work |
| **Temperature control** | Lower = predictable, higher = creative |
| **Model comparison** | Same prompt, different models → different quality |

---

## Project Structure

```
test-case-generator/
├── samples/
│   ├── registration.html    ← sample HTML form
│   └── actions.json         ← happy-path user flow
├── src/
│   ├── agent.py             ← Exercise 1: single-call agent
│   └── agent_multistep.py   ← Exercise 2: multi-step agent
└── README.md                ← this file
```

---

## Troubleshooting

**"Connection refused"** — Ollama server isn't running. Start it with `ollama serve`.

**JSON parse errors** — Smaller models sometimes wrap JSON in markdown or add
commentary. The code strips ``` fences, but if it still fails, try a larger model
or make the prompt more explicit ("Return ONLY raw JSON, no other text").

**Slow responses** — Local models depend on your hardware. If it's too slow,
try a smaller model (`phi3` is fast) or reduce `num_predict` to 2048.

**Low-quality output** — Prompt engineering is the lever. Be more specific in
your system prompt: give an example test case, specify the exact JSON schema,
add "think step by step" if the model skips reasoning.
