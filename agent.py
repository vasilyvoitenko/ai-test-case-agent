"""The agent: turns a user story into draft test cases (JSON) via the OpenAI API.

This is deliberately a plain script that calls the model directly -- NOT an IDE
assistant. That is the whole point: it can run with no human at the keyboard,
triggered by an event (see .github/workflows/on-issue.yml).
"""
import json
import os
from pathlib import Path

from openai import OpenAI

MODEL = "gpt-4o-mini"          # cheap + good enough for a demo
GENERATE_TEMPERATURE = 0.2     # low = more predictable output ("hardness")


def _load_prompt(prompt_path: str | None) -> str:
    # Resolved at call time (not import time) so callers can swap the prompt --
    # e.g. inject a deliberately "broken" prompt to prove the gate catches it.
    path = prompt_path or os.environ.get("AGENT_PROMPT", "prompts/generate.md")
    return (Path(__file__).parent / path).read_text()


def generate_test_cases(story_text: str, prompt_path: str | None = None) -> dict:
    """Call the model and return the parsed JSON output.

    Raises json.JSONDecodeError if the model returns invalid JSON -- we let that
    bubble up because "the agent produced non-JSON" is itself an eval failure.
    """
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    resp = client.chat.completions.create(
        model=MODEL,
        temperature=GENERATE_TEMPERATURE,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _load_prompt(prompt_path)},
            {"role": "user", "content": story_text},
        ],
    )
    return json.loads(resp.choices[0].message.content)
