"""CI entrypoint: triggered by GitHub Actions when an issue is opened.

This is the autonomous version of run_local.py -- no human at the keyboard:
  1. read the new issue's body (= the user story) from the event payload,
  2. run the agent + eval gate,
  3. post the result back as an issue comment,
  4. exit 0 (gate passed) or 1 (gate failed) so the Actions check goes red.

Posts the comment with urllib only -- no extra dependencies.
"""
import json
import os
import sys
import urllib.request

from agent import generate_test_cases
from evals import GateResult, run_gate


def post_comment(issue_number: int, body: str) -> None:
    repo = os.environ["GITHUB_REPOSITORY"]          # "owner/repo"
    token = os.environ["GITHUB_TOKEN"]
    url = f"https://api.github.com/repos/{repo}/issues/{issue_number}/comments"
    req = urllib.request.Request(
        url,
        data=json.dumps({"body": body}).encode(),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req) as r:
        print(f"posted comment -> HTTP {r.status}")


def markdown_report(result: GateResult, output: dict) -> str:
    verdict = "✅ **GATE PASSED**" if result.passed else "❌ **GATE FAILED**"
    lines = [f"## Test-case agent — {verdict}", ""]

    lines.append("### Layer 1 — deterministic checks")
    for c in result.det_checks:
        lines.append(f"- {'✅' if c.passed else '❌'} **{c.name}** — {c.detail}")

    if result.judge_scores is not None:
        s = result.judge_scores
        lines += [
            "",
            "### Layer 2 — LLM judge",
            f"- **coverage**: {s.get('coverage')}/5 — {s.get('coverage_reason')}",
            f"- **grounded**: {s.get('grounded')} — {s.get('grounded_reason')}",
            f"- **clarity**: {s.get('clarity')}/5 — {s.get('clarity_reason')}",
        ]
    else:
        lines += ["", "_Layer 2 skipped (layer 1 failed — fail fast)._"]

    n = len(output.get("test_cases", []))
    lines += ["", "<details><summary>Generated test cases (JSON)</summary>", "",
              "```json", json.dumps(output, indent=2), "```", "</details>",
              "", f"_{n} test cases generated._"]
    return "\n".join(lines)


def main() -> int:
    event = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    issue = event["issue"]
    number = issue["number"]
    title = issue.get("title") or ""
    story = (issue.get("body") or "").strip()

    if not story:
        post_comment(number, "⚠️ Issue body is empty — nothing to generate from.")
        return 0

    # A "negative test" for the gate itself: an eval gate that can never go red
    # is worthless. Put [broken] in the issue title to inject a known-bad agent
    # (one that invents out-of-scope features) and prove the gate blocks it.
    prompt_path = "prompts/generate_ungrounded.md" if "[broken]" in title.lower() else None
    output = generate_test_cases(story, prompt_path)
    result = run_gate(story, output)
    post_comment(number, markdown_report(result, output))
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
