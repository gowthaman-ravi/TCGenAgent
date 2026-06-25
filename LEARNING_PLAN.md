# Learning Plan — From This Exercise to Building Real AI Agents

A staged path that starts inside this repo (Ollama + the test-case generator)
and ends with you able to build production-grade agents. Each stage has a
**goal**, **do**, and a **verify** check so you know when to move on.

---

## Where you are now

You have two working examples:

- `src/agent.py` — one LLM call: prompt → JSON test cases.
- `src/agent_multistep.py` — a 4-step loop: ANALYZE → PLAN → GENERATE → VALIDATE.

You understand: prompt engineering, structured (JSON) output, the agent loop,
grounding, self-reflection, temperature, and model comparison.

The gaps to close next: **tools/function-calling**, **reliable structured
output (schemas)**, **memory/state**, **evaluation**, and **frameworks**.

---

## Stage 0 — Lock in the fundamentals (½ day)

**Goal:** Be fully fluent in the code you already have.

Do:
- Run both agents on `samples/registration.html`. Diff the two
  `generated_tests.json` outputs — does multi-step give better coverage?
- Add `print(analysis)` and `print(plan)` in `agent_multistep.py` to watch the
  model reason before it generates.
- Sweep temperature: run `agent.py` at 0.1, 0.4, and 0.8. Note which produces
  the best tests.
- Run with `mistral` and `phi3` and compare quality + speed.

Verify: You can explain, without looking, why GENERATE only receives the *plan*
and a 2-action sample instead of the full HTML.

---

## Stage 1 — Reliable structured output (1–2 days)

**Goal:** Stop hand-stripping ```` ``` ```` fences and `json.loads` failing.

This is the single biggest reliability lever. The current code's
`extract_json` is fragile by design — replace it with real schema enforcement.

Do:
- Define the test-case schema with **Pydantic** (a `TestCase` model with
  `id`, `title`, `category` as an `Enum`, `steps`, `expected`).
- Use Ollama's structured-output / `format=` option to force the model to emit
  JSON matching a JSON Schema, then validate with Pydantic.
- Compare: how often does schema-constrained generation fail vs. the
  current de-fencing hack?

Verify: Run the agent 10 times; structured output parses 10/10 with no manual
string surgery.

Concepts: JSON Schema, Pydantic validation, constrained decoding.

---

## Stage 2 — Give the agent real tools (2–3 days)

**Goal:** Move from "LLM that writes text" to "agent that calls functions."

This is Challenge A in the README, done properly.

Do:
- Write a real tool: `count_required_fields(html) -> int` and a
  `list_form_fields(html) -> list` using `html.parser` or BeautifulSoup.
- Learn **function calling / tool use**: register the tools, let the model
  decide when to call them, feed results back. Ollama supports tool calling
  with capable models (e.g. `llama3.1`+); the same pattern maps 1:1 to the
  OpenAI/Anthropic tool-use APIs.
- Ground the ANALYZE step with real tool output instead of asking the model to
  parse HTML in its head.

Verify: The agent calls `list_form_fields` itself (you didn't hard-code the
call) and the field list in its analysis exactly matches the real form.

Concepts: tool/function calling, the observe→act loop, grounding.

---

## Stage 3 — Make the output executable (2–3 days)

**Goal:** Close the loop from "test cases" to "runnable tests."

This is Challenge B. It teaches code generation + actually running what the
agent produces.

Do:
- Add a STEP 5 that converts each JSON test case into **Playwright (Python)**
  test code.
- Actually run the generated tests against a local copy of
  `registration.html` served via `python -m http.server`.
- Feed failures back into the agent (a real self-correction loop).

Verify: At least the happy-path generated test runs green against the served
page.

Concepts: code generation, execution feedback, agent self-correction.

---

## Stage 4 — Memory and multi-file state (2 days)

**Goal:** Handle more than one page; remember across runs.

This is Challenge C plus persistence.

Do:
- Batch mode: loop over a folder of `*.html` + matching `*.actions.json`,
  produce a combined suite.
- Add a simple memory: cache each page's ANALYZE result so re-runs skip
  re-analysis. Start with a JSON file; graduate to SQLite.
- (Stretch) Add semantic retrieval: embed prior test cases and retrieve
  similar ones to avoid generating duplicates across pages.

Verify: Running batch twice is noticeably faster the second time and produces
no cross-page duplicate test ids.

Concepts: state/memory, caching, (intro to) embeddings + retrieval.

---

## Stage 5 — Evaluation: prove it got better (2–3 days)

**Goal:** Replace "looks good to me" with measurable quality.

Without eval you can't tell if a prompt change helped. This is what separates
demos from real agents.

Do:
- Build a small **eval set**: 3–5 HTML forms with a hand-written "gold" list of
  scenarios that *should* be covered.
- Score each run automatically: coverage (% of gold scenarios hit), JSON
  validity rate, duplicate rate.
- Use the scores to compare: single-call vs multi-step, model A vs B,
  prompt v1 vs v2. Let data pick the winner.

Verify: You can produce a table showing multi-step beats single-call (or not)
on coverage, with numbers — not vibes.

Concepts: eval harnesses, LLM-as-judge, regression testing for prompts.

---

## Stage 6 — Adopt a framework (3–4 days)

**Goal:** Stop hand-rolling the loop; learn the industry patterns.

You've now built the primitives by hand, so a framework will *click* instead of
feeling like magic.

Do (pick one to start):
- **LangGraph** — model your ANALYZE→PLAN→GENERATE→VALIDATE as an explicit
  state graph with branches and retries.
- **Pydantic AI** — leans on the schema skills from Stage 1.
- Or the **OpenAI / Anthropic Agents SDK** if you move off local models.

Re-implement this exact test-case agent in the framework. Same behavior, less
plumbing.

Verify: Your framework version reproduces Stage 3's runnable-test output with a
graph/agent definition shorter than the hand-rolled `agent_multistep.py`.

Concepts: agent frameworks, state machines, retries/branching, observability.

---

## Stage 7 — Capstone (1 week)

**Goal:** Ship one end-to-end thing you'd show someone.

Build: a **"point it at a URL, get a runnable test suite" agent.**
- Input: a live page URL (fetch + render).
- Tools: DOM inspector, field extractor, Playwright runner.
- Loop: analyze → plan → generate → run → self-correct on failures.
- Output: a passing Playwright suite + a coverage report from your Stage 5 eval.

Verify: Hand it a form page it has never seen and get a green test suite plus a
coverage score, with no manual edits.

---

## Cross-cutting skills to pick up along the way

- **Prompt engineering depth** — few-shot examples, role prompting, "think step
  by step," output schemas. You're already doing this; get deliberate about it.
- **Cost/latency awareness** — local (Ollama) is free but slow; hosted is fast
  but metered. Learn to choose per task.
- **Observability** — log every prompt, response, and tool call. You can't debug
  an agent you can't see.
- **Safety** — the EDGE_CASE category already touches XSS/SQLi; learn prompt
  injection and why tool-using agents need guardrails.

---

## Suggested pace

| Week | Focus |
|---|---|
| 1 | Stage 0–2 (fundamentals, structured output, tools) |
| 2 | Stage 3–4 (executable output, memory/batch) |
| 3 | Stage 5–6 (evaluation, a framework) |
| 4 | Stage 7 (capstone) |

Rule of thumb: don't advance a stage until its **verify** check passes. Each
one builds on the last.
