"""Run the 2-agent chain locally and validate EVERY seam, not just the end.

    story --[agent 1]--> test cases --[agent 2]--> pytest/Playwright skeleton

Why seams matter: error accumulates down a chain. If agent 1's output is bad and
agent 2 builds on it, the mistake compounds. So:
  - the SEAM after agent 1 is a contract: agent 2 does NOT run unless agent 1's
    output passed the eval gate (don't feed garbage downstream);
  - the SEAM after agent 2 has its own check: the generated code must at least
    parse as valid Python before we'd ever trust it further.

    python run_chain.py golden/story_login.md
"""
import ast
import sys
from pathlib import Path

from agent import generate_test_cases
from agent2 import generate_automation
from evals import run_gate

GREEN, RED, DIM, BOLD, RESET = "\033[32m", "\033[31m", "\033[2m", "\033[1m", "\033[0m"


def mark(ok: bool) -> str:
    return f"{GREEN}PASS{RESET}" if ok else f"{RED}FAIL{RESET}"


def main(story_path: str) -> int:
    story = Path(story_path).read_text()

    # ---- Link 1: story -> test cases ----
    print(f"{BOLD}[Agent 1] story -> test cases{RESET}")
    cases = generate_test_cases(story)
    print(f"   generated {len(cases.get('test_cases', []))} cases\n")

    # ---- SEAM 1 (contract): only pass downstream if the gate is green ----
    print(f"{BOLD}[Seam 1] contract check (agent 1's output must pass the gate){RESET}")
    gate = run_gate(story, cases)
    for c in gate.det_checks:
        print(f"   [{mark(c.passed)}] {c.name}")
    if gate.judge_scores:
        print(f"   judge: {gate.summary}")
    print(f"   seam 1: {mark(gate.passed)}\n")

    if not gate.passed:
        print(f"{RED}{BOLD}CHAIN STOPPED at seam 1.{RESET} "
              f"Agent 2 NOT run -- we don't build automation on bad test cases.")
        print(f"{DIM}(This is the whole point: the error does not propagate.){RESET}")
        return 1

    # ---- Link 2: test cases -> automation skeleton ----
    print(f"{BOLD}[Agent 2] test cases -> pytest/Playwright skeleton{RESET}")
    code = generate_automation(cases)
    print(f"   generated {len(code.splitlines())} lines of code\n")

    # ---- SEAM 2: agent 2's output must be valid, parseable Python ----
    print(f"{BOLD}[Seam 2] output check (generated code must parse + contain tests){RESET}")
    try:
        ast.parse(code)
        parses, parse_detail = True, "valid Python"
    except SyntaxError as e:
        parses, parse_detail = False, f"SyntaxError: {e}"
    n_tests = code.count("def test_")
    has_tests = n_tests >= 1
    print(f"   [{mark(parses)}] parses        {DIM}{parse_detail}{RESET}")
    print(f"   [{mark(has_tests)}] has_tests     {DIM}{n_tests} test functions{RESET}")
    seam2_ok = parses and has_tests
    print(f"   seam 2: {mark(seam2_ok)}\n")

    if not seam2_ok:
        print(f"{RED}{BOLD}CHAIN STOPPED at seam 2.{RESET} "
              f"Agent 2 produced output that fails its contract.")
        return 1

    out = Path("generated_tests.py")
    out.write_text(code)
    print(f"{GREEN}{BOLD}CHAIN COMPLETE.{RESET} Both seams green. "
          f"Automation skeleton -> {out}")
    return 0


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "golden/story_login.md"
    sys.exit(main(path))
