"""Tests for cyclomatic complexity computation."""

import pytest
from codescanner.analysis.complexity import compute_python_complexity, compute_regex_complexity
from codescanner.models import FunctionInfo


def _fn(name="fn", line=1, end_line=5, params=0):
    return FunctionInfo(name=name, line=line, end_line=end_line, params=params)


# ── Python AST complexity ──────────────────────────────────────────────────

def test_simple_function_complexity_1():
    src = "def fn():\n    return 42\n"
    fns = [_fn(line=1)]
    compute_python_complexity(src, fns)
    assert fns[0].complexity == 1


def test_if_adds_1():
    src = "def fn(x):\n    if x > 0:\n        return x\n    return 0\n"
    fns = [_fn(line=1, end_line=4)]
    compute_python_complexity(src, fns)
    assert fns[0].complexity == 2


def test_for_loop_adds_1():
    src = "def fn(items):\n    for i in items:\n        print(i)\n"
    fns = [_fn(line=1, end_line=3)]
    compute_python_complexity(src, fns)
    assert fns[0].complexity == 2


def test_bool_op_adds_to_complexity():
    src = "def fn(a, b, c):\n    if a and b and c:\n        return True\n"
    fns = [_fn(line=1, end_line=3)]
    compute_python_complexity(src, fns)
    # if +1, and+and = 2 extra → complexity 4
    assert fns[0].complexity >= 3


def test_nested_conditions():
    src = (
        "def fn(x, y):\n"
        "    if x > 0:\n"
        "        if y > 0:\n"
        "            return x + y\n"
        "    return 0\n"
    )
    fns = [_fn(line=1, end_line=5)]
    compute_python_complexity(src, fns)
    assert fns[0].complexity == 3  # base + 2 ifs


def test_while_loop_adds_1():
    src = "def fn():\n    while True:\n        break\n"
    fns = [_fn(line=1, end_line=3)]
    compute_python_complexity(src, fns)
    assert fns[0].complexity == 2


def test_syntax_error_leaves_default():
    fns = [_fn(line=1)]
    compute_python_complexity("def broken(\n", fns)
    assert fns[0].complexity == 1  # unchanged default


# ── Regex complexity ───────────────────────────────────────────────────────

def test_regex_complexity_baseline():
    src = "function fn() {\n  return 1;\n}\n"
    fns = [_fn(line=1, end_line=3)]
    compute_regex_complexity(src, fns)
    assert fns[0].complexity >= 1


def test_regex_complexity_with_if():
    src = "function fn(x) {\n  if (x > 0) {\n    return x;\n  }\n}\n"
    fns = [_fn(line=1, end_line=5)]
    compute_regex_complexity(src, fns)
    assert fns[0].complexity >= 2
