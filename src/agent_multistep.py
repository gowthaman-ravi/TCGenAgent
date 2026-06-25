"""
Multi-Step Agent — the 'agentic' version of the test case generator.

Unlike agent.py (single LLM call), this script uses an AGENT LOOP:

    ┌──────────────────────────────────────────────────┐
    │  Step 1 — ANALYZE   : inspect the HTML, extract  │
    │                        fields, constraints, and   │
    │                        validation rules            │
    │                                                    │
    │  Step 2 — PLAN      : decide which categories of  │
    │                        tests to generate and why   │
    │                                                    │
    │  Step 3 — GENERATE  : produce the actual test      │
    │                        cases using the plan        │
    │                                                    │
    │  Step 4 — VALIDATE  : self-check — ask the model  │
    │                        to review its own output    │
    └──────────────────────────────────────────────────┘

This pattern — break a big task into reasoning steps, feed each step's
output into the next — is the core idea behind AI agents.

Usage:
    python agent_multistep.py [html_path] [actions_path] [model]
"""

import json
import sys
from pathlib import Path

import ollama

MODEL = "qwen2.5-coder:7b"


# ──────────────────────────────────────────────
# HELPER: call Ollama and return the text
# ──────────────────────────────────────────────

def ask(system: str, user: str, model: str = MODEL, temp: float = 0.3) -> str:
    """Single LLM call — thin wrapper around ollama.chat."""
    resp = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        options={"temperature": temp, "num_predict": 4096},
    )
    return resp["message"]["content"].strip()


def extract_json(text: str):
    """Best-effort JSON extraction from LLM output."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
    if text.endswith("```"):
        text = text.rsplit("```", 1)[0]
    return json.loads(text.strip())


# ──────────────────────────────────────────────
# STEP 1 — ANALYZE the HTML
# ──────────────────────────────────────────────

def step_analyze(html: str, model: str) -> str:
    print("\n  ▸ Step 1 : Analyzing HTML structure …")

    analysis = ask(
        system=(
            "You are a QA engineer. Analyze the given HTML form and list:\n"
            "1. Every input field with its id, type, and constraints "
            "   (required, minlength, maxlength, min, max, pattern).\n"
            "2. Every button and its purpose.\n"
            "3. Any implicit validation rules you can infer.\n"
            "4. Relationships between fields (e.g. password & confirmPassword must match).\n"
            "Be concise. Use bullet points."
        ),
        user=html,
        model=model,
    )

    print("    ✓ Analysis complete")
    return analysis


# ──────────────────────────────────────────────
# STEP 2 — PLAN test categories
# ──────────────────────────────────────────────

def step_plan(analysis: str, actions: dict, model: str) -> str:
    print("  ▸ Step 2 : Planning test strategy …")

    plan = ask(
        system=(
            "You are a QA engineer. Given:\n"
            "  • A field analysis of an HTML form\n"
            "  • The happy-path action sequence\n\n"
            "Produce a TEST PLAN listing specific tests to write.\n"
            "Group them into: happy_path, negative, boundary, edge_case.\n"
            "For each test, write ONE line: the test title + what to vary.\n"
            "Be specific — reference actual field ids and constraint values."
        ),
        user=(
            f"FIELD ANALYSIS:\n{analysis}\n\n"
            f"HAPPY-PATH ACTIONS:\n{json.dumps(actions, indent=2)}"
        ),
        model=model,
    )

    print("    ✓ Plan ready")
    return plan


# ──────────────────────────────────────────────
# STEP 3 — GENERATE test cases
# ──────────────────────────────────────────────

def step_generate(plan: str, actions: dict, model: str) -> list[dict]:
    print("  ▸ Step 3 : Generating test cases …")

    raw = ask(
        system=(
            "You are a QA engineer. You will receive a test plan and the "
            "happy-path action format.\n\n"
            "Generate ALL test cases from the plan as a JSON array.\n"
            "Each object must have:\n"
            '  "id", "title", "category", "steps", "expected"\n\n'
            "steps should reuse the same shape as the happy-path actions, "
            "changing only the values being tested.\n\n"
            "Return ONLY the JSON array. No markdown, no commentary."
        ),
        user=(
            f"TEST PLAN:\n{plan}\n\n"
            f"ACTION FORMAT REFERENCE:\n{json.dumps(actions['actions'][:2], indent=2)}"
        ),
        model=model,
    )

    try:
        return extract_json(raw)
    except json.JSONDecodeError:
        print("    ⚠  JSON parse failed — returning raw text for inspection")
        Path("raw_output.txt").write_text(raw)
        return []


# ──────────────────────────────────────────────
# STEP 4 — VALIDATE (self-review)
# ──────────────────────────────────────────────

def step_validate(test_cases: list[dict], analysis: str, model: str) -> str:
    print("  ▸ Step 4 : Self-reviewing test cases …")

    review = ask(
        system=(
            "You are a senior QA reviewer. You will receive:\n"
            "  • A field analysis of an HTML form\n"
            "  • A set of generated test cases\n\n"
            "Review them and report:\n"
            "1. Are there any MISSING scenarios? (list them)\n"
            "2. Are there any DUPLICATE or REDUNDANT tests?\n"
            "3. Are the expected results realistic?\n"
            "4. Overall quality score out of 10.\n"
            "Be concise."
        ),
        user=(
            f"FIELD ANALYSIS:\n{analysis}\n\n"
            f"TEST CASES:\n{json.dumps(test_cases, indent=2)}"
        ),
        model=model,
    )

    print("    ✓ Review complete")
    return review


# ──────────────────────────────────────────────
# MAIN — run the agent loop
# ──────────────────────────────────────────────

def main():
    html_path    = sys.argv[1] if len(sys.argv) > 1 else "samples/registration.html"
    actions_path = sys.argv[2] if len(sys.argv) > 2 else "samples/actions.json"
    model        = sys.argv[3] if len(sys.argv) > 3 else MODEL

    print(f"\n  Multi-Step Test Case Agent")
    print(f"  ═════════════════════════")
    print(f"  Model : {model}\n")

    html    = Path(html_path).read_text()
    actions = json.loads(Path(actions_path).read_text())

    # ── Agent loop ──
    analysis   = step_analyze(html, model)
    plan       = step_plan(analysis, actions, model)
    test_cases = step_generate(plan, actions, model)
    review     = step_validate(test_cases, analysis, model)

    # ── Output ──
    print(f"\n{'═' * 55}")
    print(f"  Generated {len(test_cases)} test cases")
    print(f"{'═' * 55}")

    for tc in test_cases:
        tid = tc.get("id", "?")
        cat = tc.get("category", "?")
        ttl = tc.get("title", "untitled")
        print(f"  [{tid}] ({cat}) {ttl}")

    print(f"\n{'─' * 55}")
    print("  SELF-REVIEW:")
    print(f"{'─' * 55}")
    print(f"  {review}")

    Path("generated_tests.json").write_text(json.dumps(test_cases, indent=2))
    Path("review.txt").write_text(review)
    print(f"\n  ✓ Saved: generated_tests.json, review.txt\n")


if __name__ == "__main__":
    main()
