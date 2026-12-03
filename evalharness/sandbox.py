"""Runs model-written code against test cases in a separate Python process with a time limit."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

RUNNER = r'''
import json, sys, importlib.util
spec = importlib.util.spec_from_file_location("solution", sys.argv[1])
results = []
try:
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, sys.argv[2])
except Exception as e:
    print(json.dumps({"load_error": f"{type(e).__name__}: {e}"}))
    sys.exit(0)
cases = json.loads(open(sys.argv[3], encoding="utf-8").read())
for c in cases:
    try:
        got = fn(*c["args"])
        ok = got == c["expected"]
        results.append({"args": c["args"], "expected": c["expected"], "got": repr(got), "passed": ok})
    except Exception as e:
        results.append({"args": c["args"], "expected": c["expected"], "got": f"{type(e).__name__}: {e}", "passed": False})
print(json.dumps({"results": results}))
'''


def run_tests(code: str, function: str, tests: list[dict], timeout: float = 5.0) -> dict:
    """Return {"results": [...]} or {"load_error": "..."} / {"timeout": True}."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "solution.py").write_text(code, encoding="utf-8")
        (tmp / "cases.json").write_text(json.dumps(tests), encoding="utf-8")
        (tmp / "runner.py").write_text(RUNNER, encoding="utf-8")
        try:
            out = subprocess.run(
                [sys.executable, "-I", str(tmp / "runner.py"), str(tmp / "solution.py"), function, str(tmp / "cases.json")],
                capture_output=True, text=True, timeout=timeout, cwd=tmp,
            )
        except subprocess.TimeoutExpired:
            return {"timeout": True}
        lines = [l for l in out.stdout.strip().splitlines() if l.startswith("{")]
        if not lines:
            return {"load_error": (out.stderr.strip().splitlines() or ["no output"])[-1]}
        return json.loads(lines[-1])
