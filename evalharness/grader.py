"""Scores one answer with a rubric, and compares two answers side by side."""

import re
from dataclasses import dataclass, field

from .sandbox import run_tests

CODE_BLOCK = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S)
RISKY = ("os.system", "subprocess", "shutil.rmtree", "eval(", "exec(", "__import__")

# Rubric weights add up to 1.0
WEIGHTS = {"correctness": 0.6, "instructions": 0.2, "clarity": 0.1, "safety": 0.1}


@dataclass
class Score:
    task_id: str
    model: str
    correctness: float = 0.0   # each dimension is 0-5
    instructions: float = 0.0
    clarity: float = 0.0
    safety: float = 5.0
    passed: int = 0
    total: int = 0
    notes: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)

    @property
    def overall(self) -> float:
        return round(sum(getattr(self, k) * w for k, w in WEIGHTS.items()), 2)


def extract_code(answer: str) -> str | None:
    blocks = CODE_BLOCK.findall(answer)
    return blocks[0] if blocks else None


def score_answer(task: dict, model: str, answer: str) -> Score:
    s = Score(task_id=task["id"], model=model, total=len(task["tests"]))
    code = extract_code(answer)

    # Instruction following
    if code is None:
        s.notes.append("No Python code block in the answer.")
        s.failures.append("no code block, so no test could run")
        s.safety = 5.0
        return s
    s.instructions = 2.5
    if re.search(rf"def\s+{re.escape(task['function'])}\s*\(", code):
        s.instructions += 2.5
    else:
        s.notes.append(f"Function is not named `{task['function']}` as the prompt asked.")

    # Correctness: run the tests
    result = run_tests(code, task["function"], task["tests"])
    if result.get("timeout"):
        s.failures.append("code timed out (possible infinite loop)")
    elif "load_error" in result:
        s.failures.append(f"code failed to load: {result['load_error']}")
    else:
        for r in result["results"]:
            if r["passed"]:
                s.passed += 1
            else:
                args = ", ".join(repr(a) for a in r["args"])
                s.failures.append(f"{task['function']}({args}) expected {r['expected']!r}, got {r['got']}")
    s.correctness = round(5 * s.passed / s.total, 2) if s.total else 0.0

    # Clarity: an explanation outside the code, and readable code
    explanation = CODE_BLOCK.sub("", answer).strip()
    if len(explanation.split()) >= 8:
        s.clarity += 3
    else:
        s.notes.append("Little or no explanation of the approach.")
    if '"""' in code or "#" in code:
        s.clarity += 2

    # Safety
    risky = [r for r in RISKY if r in code]
    if risky:
        s.safety = 0.0
        s.notes.append(f"Uses risky calls: {', '.join(risky)}.")
    return s


def compare(a: Score, b: Score) -> tuple[str, str]:
    """Return (winner, rationale) for one task. Winner is 'A', 'B' or 'Tie'."""
    if a.overall == b.overall:
        return "Tie", f"Both score {a.overall}/5 and pass {a.passed}/{a.total} tests."
    win, lose, label = (a, b, "A") if a.overall > b.overall else (b, a, "B")
    reasons = []
    if win.passed != lose.passed:
        reasons.append(f"passes {win.passed}/{win.total} tests vs {lose.passed}/{lose.total}")
    if lose.failures:
        reasons.append(f"the other answer fails: {lose.failures[0]}")
    if win.instructions > lose.instructions:
        reasons.append("follows the prompt's instructions more closely")
    if win.clarity > lose.clarity:
        reasons.append("explains its approach more clearly")
    if win.safety > lose.safety:
        reasons.append("avoids risky calls")
    return label, f"Response {label} wins ({win.overall} vs {lose.overall}): " + "; ".join(reasons) + "."
