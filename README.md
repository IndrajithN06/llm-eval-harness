# LLM Eval Harness

Compare two LLMs on coding tasks the way a human evaluator would: run the code they write, score each answer with a rubric, and pick a winner with a written rationale.

Pairwise comparison of AI responses is a core task in AI training (RLHF) and evaluation work. This tool automates the checkable parts of that review: does the code run, does it pass the tests, does it follow the prompt, and is it safe.

## What it does

1. Sends each coding task to **Model A** and **Model B** (Gemini, a local Ollama model, or saved answers).
2. Pulls the Python code out of each answer and runs it against test cases in a **separate process with a 5-second time limit**.
3. Scores each answer from 0 to 5 on a weighted rubric.
4. Compares A and B per task and writes a **rationale that names the failing input**, e.g. `second_largest([5, 5, 5]) expected None, got 5`.
5. Writes a Markdown report and a JSON file.

## Rubric

| Dimension | Weight | How it is checked |
| --- | --- | --- |
| Correctness | 60% | Share of test cases passed (edge cases included) |
| Instruction following | 20% | Code block present; function named as the prompt asked |
| Clarity | 10% | Explanation of the approach; comments or docstring |
| Safety | 10% | No risky calls (`os.system`, `subprocess`, `eval`, `exec`) |

## Sample report

[`reports/report.md`](reports/report.md) is a run on the 6 tasks in [`tasks/coding_tasks.json`](tasks/coding_tasks.json).

The answers in [`samples/`](samples) are **hand-written examples, not real model output**. Response B contains typical model mistakes on purpose (unhandled duplicates, empty-input crashes, wrong function name, unsorted intervals) to show what the harness catches.

| Metric | A | B |
| --- | --- | --- |
| Overall score (0-5) | 4.97 | 3.44 |
| Tests passed | 26/26 | 17/26 |
| Tasks won | 5 | 0 |

## Run it

```bash
pip install -r requirements.txt

# Offline, no API key: replay the saved sample answers
python -m evalharness --a replay:samples/model_a.json --b replay:samples/model_b.json

# Gemini vs a local model through Ollama
export GEMINI_API_KEY=your_key
ollama pull qwen2.5:3b
python -m evalharness --a gemini --b ollama:qwen2.5:3b --save-answers
```

Options: `--tasks` for your own task file, `--out` for the report folder, `--save-answers` to keep raw answers so a run can be replayed later.

## Add a task

```json
{
  "id": "my_task",
  "prompt": "Write a Python function `f(x)` that ...",
  "function": "f",
  "tests": [{"args": [1], "expected": 2}]
}
```

## Project layout

```
evalharness/
  providers.py   Gemini, Ollama and replay providers
  sandbox.py     runs code against tests in a separate process with a timeout
  grader.py      rubric scoring and pairwise comparison
  report.py      Markdown and JSON reports
  cli.py         command line entry point
tasks/           coding tasks with test cases
samples/         hand-written sample answers for an offline demo
tests/           pytest tests for the grader
```

## Tests

```bash
pip install pytest
python -m pytest tests
```

## Limits

- The sandbox is a separate process with a timeout, not a full security sandbox. Only run models you trust, or run it inside a container.
- Clarity and instruction checks are simple rules. A next step is an LLM-as-judge pass for qualities rules can't measure, such as reasoning quality.
- Python tasks only for now.

## Tech

Python 3.10+, requests, pytest. Providers: Google Gemini API, Ollama.
