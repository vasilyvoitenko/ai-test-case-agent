"""The eval gate: two layers of quality control over the agent's output.

Layer 1 -- deterministic checks (cheap, run first, no LLM): schema, counts,
           structural invariants, forbidden content.
Layer 2 -- LLM-as-judge (only if layer 1 passed): scores the output against a
           rubric for things code cannot check (coverage, groundedness, clarity).

The gate is the combination of both. This file is the heart of the role:
it turns "I eyeball the output" into something measurable and automatable.
"""
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from openai import OpenAI

JUDGE_MODEL = "gpt-4o-mini"
JUDGE_TEMPERATURE = 0.0  # judging should be as deterministic as possible
JUDGE_PROMPT = (Path(__file__).parent / "prompts" / "judge.md").read_text()

# Thresholds -- the knobs you would tune from feedback (their "hardness").
MIN_TEST_CASES = 3
MIN_COVERAGE = 3   # judge coverage score (0-5)
MIN_CLARITY = 3    # judge clarity score (0-5)

REQUIRED_FIELDS = {"id", "title", "type", "preconditions", "steps", "expected_result"}
PII_PATTERNS = {
    "email": r"[A-Za-z0-9._%+-]+@(?!example\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "card": r"\b(?:\d[ -]*?){13,16}\b",
    "phone": r"\+?\d[\d ()-]{8,}\d",
}


@dataclass
class Check:
    name: str
    passed: bool
    detail: str


# ---------- Layer 1: deterministic checks ----------

def deterministic_checks(output: dict) -> list[Check]:
    checks: list[Check] = []
    cases = output.get("test_cases", [])

    # 1. schema: every case has all required fields
    bad = [c.get("id", "?") for c in cases if not REQUIRED_FIELDS.issubset(c)]
    checks.append(Check(
        "schema", not bad and bool(cases),
        "all cases have required fields" if not bad else f"missing fields in: {bad}",
    ))

    # 2. minimum number of test cases
    checks.append(Check(
        "min_count", len(cases) >= MIN_TEST_CASES,
        f"{len(cases)} cases (need >= {MIN_TEST_CASES})",
    ))

    # 3. has at least one positive AND one negative
    types = {c.get("type") for c in cases}
    checks.append(Check(
        "positive_and_negative", {"positive", "negative"}.issubset(types),
        f"types present: {sorted(t for t in types if t)}",
    ))

    # 4. no empty fields (steps non-empty, expected_result non-empty)
    empties = [
        c.get("id", "?") for c in cases
        if not c.get("steps") or not str(c.get("expected_result", "")).strip()
    ]
    checks.append(Check(
        "no_empty_fields", not empties,
        "no empty steps/results" if not empties else f"empty in: {empties}",
    ))

    # 5. no PII / forbidden content (a banking-style guardrail)
    blob = json.dumps(output)
    hits = [name for name, pat in PII_PATTERNS.items() if re.search(pat, blob)]
    checks.append(Check(
        "no_pii", not hits,
        "clean" if not hits else f"possible PII: {hits}",
    ))

    return checks


# ---------- Layer 2: LLM-as-judge ----------

def judge(story_text: str, output: dict) -> dict:
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    user = (
        f"USER STORY:\n{story_text}\n\n"
        f"GENERATED TEST CASES:\n{json.dumps(output, indent=2)}"
    )
    resp = client.chat.completions.create(
        model=JUDGE_MODEL,
        temperature=JUDGE_TEMPERATURE,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": JUDGE_PROMPT},
            {"role": "user", "content": user},
        ],
    )
    return json.loads(resp.choices[0].message.content)


# ---------- The gate ----------

@dataclass
class GateResult:
    passed: bool
    det_checks: list[Check]
    judge_scores: dict | None
    summary: str


def run_gate(story_text: str, output: dict) -> GateResult:
    det = deterministic_checks(output)
    det_passed = all(c.passed for c in det)

    if not det_passed:
        # Layer 1 failed -> don't waste a judge call. Fail fast.
        failed = [c.name for c in det if not c.passed]
        return GateResult(False, det, None, f"deterministic checks failed: {failed}")

    scores = judge(story_text, output)
    judge_passed = (
        scores.get("coverage", 0) >= MIN_COVERAGE
        and scores.get("grounded") == "yes"
        and scores.get("clarity", 0) >= MIN_CLARITY
    )
    summary = (
        f"coverage={scores.get('coverage')} grounded={scores.get('grounded')} "
        f"clarity={scores.get('clarity')}"
    )
    return GateResult(judge_passed, det, scores, summary)
