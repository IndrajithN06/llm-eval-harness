"""Writes the comparison as a Markdown report and a JSON file."""

import json
from dataclasses import asdict
from datetime import date

from .grader import WEIGHTS, Score


def _avg(xs):
    return round(sum(xs) / len(xs), 2) if xs else 0.0


def build_markdown(name_a: str, name_b: str, rows: list[tuple[Score, Score, str, str]]) -> str:
    a_scores = [r[0] for r in rows]
    b_scores = [r[1] for r in rows]
    wins = {"A": 0, "B": 0, "Tie": 0}
    for _, _, w, _ in rows:
        wins[w] += 1

    out = [
        "# LLM Evaluation Report",
        "",
        f"Run on {date.today().isoformat()} · {len(rows)} coding tasks",
        "",
        f"- **Response A:** `{name_a}`",
        f"- **Response B:** `{name_b}`",
        "",
        "## Summary",
        "",
        "| Metric | A | B |",
        "| --- | --- | --- |",
        f"| Overall score (0-5) | {_avg([s.overall for s in a_scores])} | {_avg([s.overall for s in b_scores])} |",
        f"| Tests passed | {sum(s.passed for s in a_scores)}/{sum(s.total for s in a_scores)} | {sum(s.passed for s in b_scores)}/{sum(s.total for s in b_scores)} |",
        f"| Tasks won | {wins['A']} | {wins['B']} |",
        "",
        f"Ties: {wins['Tie']}.",
        "",
        "Rubric weights: " + ", ".join(f"{k} {int(w * 100)}%" for k, w in WEIGHTS.items()) + ".",
        "",
        "## Per-task results",
        "",
        "| Task | A score | B score | A tests | B tests | Winner |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for a, b, w, _ in rows:
        out.append(f"| {a.task_id} | {a.overall} | {b.overall} | {a.passed}/{a.total} | {b.passed}/{b.total} | {w} |")

    out += ["", "## Rationales", ""]
    for a, b, w, why in rows:
        out.append(f"### {a.task_id}")
        out.append("")
        out.append(why)
        for label, s in (("A", a), ("B", b)):
            issues = s.failures[:3] + s.notes
            if issues:
                out.append("")
                out.append(f"Issues in {label}:")
                out += [f"- {i}" for i in issues]
        out.append("")
    return "\n".join(out)


def build_json(rows) -> str:
    return json.dumps(
        [{"task": a.task_id, "A": {**asdict(a), "overall": a.overall}, "B": {**asdict(b), "overall": b.overall}, "winner": w, "rationale": why}
         for a, b, w, why in rows],
        indent=2,
    )
