# Autonomous test-case agent with an eval gate

An LLM agent that turns a user story into draft test cases — and an automated
**eval gate** that judges its own output before a human ever sees it. Runs
**autonomously in CI**: opening a GitHub issue triggers it.

Built as a demo of three things production agent systems need: **autonomy**
(runs without a human at the keyboard), **CI/CD integration** (event-triggered),
and **evals** (automated quality control of a non-deterministic output).

## How it works

```
GitHub Issue opened  (= a user story)
        │  on: issues  (event trigger, not a human)
        ▼
   agent.py ──────────► OpenAI API        draft test cases (JSON)
        │
        ▼
   evals.py  (the gate)
   ├─ Layer 1: deterministic checks   schema · count · pos+neg · no-empty · no-PII
   │           (pure code: cheap, instant, 100% repeatable — checks FORM)
   └─ Layer 2: LLM-as-judge by rubric  coverage · groundedness · clarity
               (only if Layer 1 passed — checks MEANING)
        │
        ▼
   PASS → comment on the issue, green check
   FAIL → comment on the issue, red check (blocks)
```

Layer 1 catches a malformed/incomplete output. Layer 2 catches what code can't:
a well-formed output that **hallucinates** scope not in the story.

## Run locally

```bash
python -m venv .venv && ./.venv/bin/pip install -r requirements.txt
export OPENAI_API_KEY="sk-..."

# one story, full report
./.venv/bin/python run_local.py golden/story_login.md

# the whole golden set + aggregate metrics (regression suite for the agent)
./.venv/bin/python run_evals.py
```

Swap in a deliberately broken agent to watch the gate catch it:

```bash
# omits negative cases  -> Layer 1 fails (fail fast, judge skipped)
AGENT_PROMPT=prompts/generate_positive_only.md ./.venv/bin/python run_local.py golden/story_login.md

# invents out-of-scope features -> Layer 1 passes, Layer 2 catches grounded=no
AGENT_PROMPT=prompts/generate_ungrounded.md ./.venv/bin/python run_local.py golden/story_login.md
```

## Run in CI

Push to GitHub, add an `OPENAI_API_KEY` repository secret, then open an issue
whose body is a user story. The workflow (`.github/workflows/on-issue.yml`)
generates test cases, runs the gate, and comments the verdict back.

## Key ideas

| Term | Here |
|---|---|
| **golden set** | `golden/*.md` — fixed inputs, the agent's regression suite |
| **rubric** | `prompts/judge.md` — explicit criteria = the spec of "good" |
| **threshold** | `MIN_COVERAGE`, `PASS_RATE_BAR` — tunable strictness knobs |
| **metrics over time** | `metrics_history.jsonl` — see regressions, don't guess |
| **fail fast** | cheap deterministic checks gate the expensive judge call |
