"""Run the whole pipeline locally on a story file and print a report.

    python run_local.py golden/story_login.md

Exit code 0 = gate passed, 1 = gate failed. (Same contract a CI job uses.)
"""
import json
import sys
from pathlib import Path

from agent import generate_test_cases
from evals import run_gate

GREEN, RED, DIM, BOLD, RESET = "\033[32m", "\033[31m", "\033[2m", "\033[1m", "\033[0m"


def mark(ok: bool) -> str:
    return f"{GREEN}PASS{RESET}" if ok else f"{RED}FAIL{RESET}"


def main(story_path: str) -> int:
    story = Path(story_path).read_text()

    print(f"{BOLD}1) Agent: generating test cases...{RESET}")
    output = generate_test_cases(story)
    Path("last_output.json").write_text(json.dumps(output, indent=2))
    print(f"   got {len(output.get('test_cases', []))} test cases "
          f"{DIM}(saved to last_output.json){RESET}\n")

    print(f"{BOLD}2) Eval gate{RESET}")
    result = run_gate(story, output)

    print(f"   {BOLD}Layer 1 - deterministic checks{RESET}")
    for c in result.det_checks:
        print(f"     [{mark(c.passed)}] {c.name:22} {DIM}{c.detail}{RESET}")

    if result.judge_scores is not None:
        s = result.judge_scores
        print(f"   {BOLD}Layer 2 - LLM judge{RESET}")
        print(f"     coverage:  {s.get('coverage')}/5  {DIM}{s.get('coverage_reason')}{RESET}")
        print(f"     grounded:  {s.get('grounded')}    {DIM}{s.get('grounded_reason')}{RESET}")
        print(f"     clarity:   {s.get('clarity')}/5  {DIM}{s.get('clarity_reason')}{RESET}")
    else:
        print(f"   {DIM}Layer 2 skipped (layer 1 failed -- fail fast){RESET}")

    print(f"\n{BOLD}GATE: {mark(result.passed)}{RESET}  {DIM}{result.summary}{RESET}")
    return 0 if result.passed else 1


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "golden/story_login.md"
    sys.exit(main(path))
