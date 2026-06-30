"""Run the agent + gate over the WHOLE golden set and report aggregate metrics.

    python run_evals.py

A golden set is your regression suite for a non-deterministic system: a fixed
set of inputs you re-run whenever the prompt, model, or thresholds change, so a
change that quietly makes outputs worse shows up as a metric drop.

Each run appends one record to metrics_history.jsonl -> that is "metrics over
time": change the prompt (e.g. AGENT_PROMPT=prompts/generate_ungrounded.md) and
watch pass_rate and grounded fall in the history.
"""
import glob
import json
import os
import time
from pathlib import Path

from agent import generate_test_cases
from evals import run_gate

GREEN, RED, DIM, BOLD, RESET = "\033[32m", "\033[31m", "\033[2m", "\033[1m", "\033[0m"

# The suite is green only if at least this share of stories pass the gate.
# Another tunable "hardness" knob.
PASS_RATE_BAR = 0.8


def main() -> int:
    prompt_label = os.environ.get("AGENT_PROMPT", "prompts/generate.md")
    stories = sorted(glob.glob("golden/*.md"))
    rows = []

    for path in stories:
        story = Path(path).read_text()
        output = generate_test_cases(story)
        res = run_gate(story, output)
        s = res.judge_scores or {}
        rows.append({
            "story": Path(path).stem,
            "passed": res.passed,
            "coverage": s.get("coverage"),
            "grounded": s.get("grounded"),
            "clarity": s.get("clarity"),
        })

    # ---- aggregate metrics ----
    n = len(rows)
    passed = sum(r["passed"] for r in rows)
    covs = [r["coverage"] for r in rows if isinstance(r["coverage"], int)]
    clars = [r["clarity"] for r in rows if isinstance(r["clarity"], int)]
    metrics = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "prompt": prompt_label,
        "n": n,
        "pass_rate": round(passed / n, 2) if n else 0.0,
        "avg_coverage": round(sum(covs) / len(covs), 2) if covs else None,
        "avg_clarity": round(sum(clars) / len(clars), 2) if clars else None,
        "grounded_no": sum(1 for r in rows if r["grounded"] == "no"),
    }

    # ---- report ----
    print(f"{BOLD}Golden set: {n} stories   prompt={prompt_label}{RESET}\n")
    print(f"  {'story':22} {'gate':6} {'cov':>4} {'grnd':>5} {'clar':>5}")
    for r in rows:
        gate = f"{GREEN}PASS{RESET}" if r["passed"] else f"{RED}FAIL{RESET}"
        print(f"  {r['story']:22} {gate}  {str(r['coverage']):>4} "
              f"{str(r['grounded']):>5} {str(r['clarity']):>5}")

    print(f"\n{BOLD}Aggregate metrics{RESET}")
    for k, v in metrics.items():
        print(f"  {k:14} {v}")

    # ---- append to history (metrics over time) ----
    with open("metrics_history.jsonl", "a") as f:
        f.write(json.dumps(metrics) + "\n")
    print(f"\n{DIM}appended to metrics_history.jsonl{RESET}")

    ok = metrics["pass_rate"] >= PASS_RATE_BAR
    verdict = f"{GREEN}SUITE PASS{RESET}" if ok else f"{RED}SUITE FAIL{RESET}"
    print(f"\n{BOLD}{verdict}{RESET}  pass_rate={metrics['pass_rate']} "
          f"(bar {PASS_RATE_BAR})")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
