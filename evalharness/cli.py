"""Command line: python -m evalharness --a <provider> --b <provider>"""

import argparse
import json
from pathlib import Path

from .grader import compare, score_answer
from .providers import make_provider
from .report import build_json, build_markdown


def main(argv=None):
    p = argparse.ArgumentParser(description="Compare two LLMs on coding tasks: run their code, score with a rubric, pick a winner.")
    p.add_argument("--a", required=True, help="Provider for response A: gemini[:model], ollama[:model] or replay:<file.json>")
    p.add_argument("--b", required=True, help="Provider for response B")
    p.add_argument("--tasks", default="tasks/coding_tasks.json", help="Tasks file")
    p.add_argument("--out", default="reports", help="Folder for the report")
    p.add_argument("--save-answers", action="store_true", help="Save raw answers so the run can be replayed offline")
    args = p.parse_args(argv)

    tasks = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
    pa, pb = make_provider(args.a), make_provider(args.b)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    rows, raw = [], {pa.name: {}, pb.name: {}}
    for t in tasks:
        ans_a = pa.generate(t["id"], t["prompt"])
        ans_b = pb.generate(t["id"], t["prompt"])
        raw[pa.name][t["id"]], raw[pb.name][t["id"]] = ans_a, ans_b
        sa, sb = score_answer(t, pa.name, ans_a), score_answer(t, pb.name, ans_b)
        winner, why = compare(sa, sb)
        rows.append((sa, sb, winner, why))
        print(f"{t['id']:<20} A {sa.overall:<5} B {sb.overall:<5} -> {winner}")

    (out / "report.md").write_text(build_markdown(pa.name, pb.name, rows), encoding="utf-8")
    (out / "report.json").write_text(build_json(rows), encoding="utf-8")
    if args.save_answers:
        for name, answers in raw.items():
            safe = name.replace(":", "_").replace("/", "_")
            (out / f"answers_{safe}.json").write_text(json.dumps(answers, indent=2), encoding="utf-8")
    print(f"\nReport written to {out / 'report.md'}")


if __name__ == "__main__":
    main()
