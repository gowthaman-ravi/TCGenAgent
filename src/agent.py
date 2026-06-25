"""
Test Case Generator Agent — powered by a local Ollama model.

This agent reads an HTML page and a JSON action sequence, then asks
a local LLM to produce structured test cases covering happy-path,
negative, boundary, and edge-case scenarios.

Prerequisites
─────────────
  1. Install Ollama          → https://ollama.com/download
  2. Pull a model            → ollama pull llama3.2
  3. Install Python package  → pip install ollama
  4. Run this script         → python agent.py
"""

import json
import sys
from pathlib import Path

import ollama


# ──────────────────────────────────────────────
# 1. LOAD INPUTS
# ──────────────────────────────────────────────

def load_html(path: str) -> str:
    """Read the HTML page that the tests will target."""
    return Path(path).read_text()


def load_actions(path: str) -> dict:
    """Read the JSON action sequence (the 'happy path')."""
    return json.loads(Path(path).read_text())


# ──────────────────────────────────────────────
# 2. BUILD THE PROMPT
# ──────────────────────────────────────────────

SYSTEM_PROMPT = """You are a senior QA engineer. You will receive:
  • An HTML page (the system under test)
  • A JSON action sequence (the happy-path user flow)

Your job is to generate test cases in JSON format.

RULES:
1. Always start with the happy-path test (the provided actions working correctly).
2. Then generate NEGATIVE tests — wrong inputs, missing fields, invalid formats.
3. Then generate BOUNDARY tests — min/max lengths, edge values for numbers.
4. Then generate EDGE-CASE tests — special characters, SQL injection strings,
   XSS payloads, extremely long strings, unicode, empty strings.
5. Each test case must include:
   - "id"          : short identifier like "TC_001"
   - "title"       : one-line summary
   - "category"    : one of "happy_path", "negative", "boundary", "edge_case"
   - "steps"       : array of action objects (same shape as the input actions)
   - "expected"    : what should happen (success message, validation error, etc.)

Return ONLY a JSON array of test case objects. No markdown, no explanation.
"""


def build_user_prompt(html: str, actions: dict) -> str:
    """Combine HTML + actions into a single user message."""
    return (
        "HTML PAGE:\n"
        "```html\n"
        f"{html}\n"
        "```\n\n"
        "ACTION SEQUENCE (happy path):\n"
        "```json\n"
        f"{json.dumps(actions, indent=2)}\n"
        "```\n\n"
        "Generate test cases now."
    )


# ──────────────────────────────────────────────
# 3. CALL THE LOCAL OLLAMA MODEL
# ──────────────────────────────────────────────

def generate_test_cases(
    html: str,
    actions: dict,
    model: str = "llama3.2",
) -> list[dict]:
    """
    Send the prompt to the local Ollama model and parse the response.

    This is the core 'agent' step — you can swap the model name to
    experiment with different LLMs (mistral, codellama, phi3, etc.)
    """
    user_prompt = build_user_prompt(html, actions)

    print(f"  → Calling Ollama ({model}) …")

    response = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_prompt},
        ],
        options={
            "temperature": 0.4,   # lower = more deterministic
            "num_predict":  4096, # max tokens in the response
        },
    )

    raw = response["message"]["content"]

    # ── Try to extract JSON from the response ──
    # Models sometimes wrap output in ```json ... ``` fences.
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]       # drop opening fence
    if raw.endswith("```"):
        raw = raw.rsplit("```", 1)[0]     # drop closing fence
    raw = raw.strip()

    try:
        test_cases = json.loads(raw)
    except json.JSONDecodeError:
        print("\n⚠  Model returned non-JSON. Raw output:\n")
        print(raw)
        print("\n── TIP: try a larger model or adjust the prompt. ──\n")
        return []

    return test_cases


# ──────────────────────────────────────────────
# 4. DISPLAY / SAVE RESULTS
# ──────────────────────────────────────────────

def print_summary(test_cases: list[dict]) -> None:
    """Print a readable summary of generated tests."""
    if not test_cases:
        print("No test cases generated.")
        return

    counts = {}
    for tc in test_cases:
        cat = tc.get("category", "unknown")
        counts[cat] = counts.get(cat, 0) + 1

    print(f"\n{'═' * 55}")
    print(f"  Generated {len(test_cases)} test cases")
    print(f"{'═' * 55}")
    for cat, n in sorted(counts.items()):
        print(f"  {cat:<15} : {n}")
    print(f"{'─' * 55}")

    for tc in test_cases:
        tc_id    = tc.get("id", "?")
        title    = tc.get("title", "untitled")
        category = tc.get("category", "?")
        expected = tc.get("expected", "")
        print(f"\n  [{tc_id}] ({category}) {title}")
        print(f"    Expected → {expected}")


def save_results(test_cases: list[dict], path: str) -> None:
    """Write the full test-case JSON to a file."""
    Path(path).write_text(json.dumps(test_cases, indent=2))
    print(f"\n  ✓ Full results saved to {path}")


# ──────────────────────────────────────────────
# 5. MAIN
# ──────────────────────────────────────────────

def main():
    html_path    = sys.argv[1] if len(sys.argv) > 1 else "samples/registration.html"
    actions_path = sys.argv[2] if len(sys.argv) > 2 else "samples/actions.json"
    model_name   = sys.argv[3] if len(sys.argv) > 3 else "qwen2.5-coder:7b"
    output_path  = "generated_tests.json"

    print(f"\n  Test Case Generator Agent")
    print(f"  ─────────────────────────")
    print(f"  HTML    : {html_path}")
    print(f"  Actions : {actions_path}")
    print(f"  Model   : {model_name}")

    html    = load_html(html_path)
    actions = load_actions(actions_path)

    test_cases = generate_test_cases(html, actions, model=model_name)

    print_summary(test_cases)
    save_results(test_cases, output_path)


if __name__ == "__main__":
    main()
