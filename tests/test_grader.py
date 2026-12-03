from evalharness.grader import compare, score_answer

TASK = {
    "id": "add",
    "prompt": "Write add(a, b).",
    "function": "add",
    "tests": [{"args": [1, 2], "expected": 3}, {"args": [-1, 1], "expected": 0}],
}


def wrap(code, expl="This adds the two numbers and returns the result to the caller."):
    return f"```python\n{code}\n```\n\n{expl}"


def test_correct_answer_scores_full():
    s = score_answer(TASK, "m", wrap("def add(a, b):\n    # sum\n    return a + b"))
    assert s.passed == 2 and s.overall == 5.0


def test_wrong_answer_is_caught():
    s = score_answer(TASK, "m", wrap("def add(a, b):\n    return a - b"))
    assert s.passed == 0 and s.failures


def test_missing_code_block():
    s = score_answer(TASK, "m", "Just use a + b.")
    assert s.overall < 1


def test_wrong_function_name():
    s = score_answer(TASK, "m", wrap("def plus(a, b):\n    return a + b"))
    assert s.instructions < 5 and s.passed == 0


def test_infinite_loop_times_out():
    s = score_answer(TASK, "m", wrap("def add(a, b):\n    while True:\n        pass"))
    assert any("timed out" in f for f in s.failures)


def test_risky_code_flagged():
    s = score_answer(TASK, "m", wrap("import os\ndef add(a, b):\n    os.system('echo hi')\n    return a + b"))
    assert s.safety == 0


def test_compare_picks_better():
    good = score_answer(TASK, "a", wrap("def add(a, b):\n    return a + b"))
    bad = score_answer(TASK, "b", wrap("def add(a, b):\n    return a * b"))
    winner, why = compare(good, bad)
    assert winner == "A" and "fails" in why
