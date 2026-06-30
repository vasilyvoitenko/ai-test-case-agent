"""Agent 2 of the chain: test cases (JSON) -> pytest/Playwright skeleton (code).

This is the second link in the chain  story -> [agent 1] cases -> [agent 2] code.
The point of the demo is the SEAM between agent 1 and agent 2, not this code's
polish: agent 2 must only ever run on input that passed agent 1's gate, and its
own output is validated before anything downstream trusts it (see run_chain.py).
"""
import json
import os
from pathlib import Path

from openai import OpenAI

MODEL = "gpt-4o-mini"
TEMPERATURE = 0.2
PROMPT = (Path(__file__).parent / "prompts" / "automate.md").read_text()


def _strip_fences(code: str) -> str:
    # Models sometimes wrap code in ```python ... ``` despite instructions.
    code = code.strip()
    if code.startswith("```"):
        lines = code.splitlines()
        lines = lines[1:]                       # drop opening ```python
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]                  # drop closing ```
        code = "\n".join(lines)
    return code.strip() + "\n"


def generate_automation(test_cases: dict) -> str:
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    resp = client.chat.completions.create(
        model=MODEL,
        temperature=TEMPERATURE,
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps(test_cases, indent=2)},
        ],
    )
    return _strip_fences(resp.choices[0].message.content)
