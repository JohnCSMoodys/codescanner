"""Tests for code smell detection."""

import pytest
from codescanner.analysis.smells import detect_smells
from codescanner.models import FunctionInfo, ClassInfo


def _fn(name="fn", line=1, end_line=10, params=1, complexity=1):
    return FunctionInfo(name=name, line=line, end_line=end_line, params=params, complexity=complexity)


def _cls(name="Cls", line=1, end_line=10, methods=1):
    return ClassInfo(name=name, line=line, end_line=end_line, method_count=methods)


# ── long function ──────────────────────────────────────────────────────────

def test_long_function_flagged():
    fn = _fn(end_line=100)  # 100 lines > threshold 50
    issues = detect_smells("", "Python", [fn], [])
    kinds = [i.kind for i in issues]
    assert "long_function" in kinds


def test_short_function_ok():
    fn = _fn(end_line=10)  # 10 lines
    issues = detect_smells("", "Python", [fn], [])
    kinds = [i.kind for i in issues]
    assert "long_function" not in kinds


# ── long parameter list ────────────────────────────────────────────────────

def test_many_params_flagged():
    fn = _fn(params=7)
    issues = detect_smells("", "Python", [fn], [])
    kinds = [i.kind for i in issues]
    assert "long_parameter_list" in kinds


def test_few_params_ok():
    fn = _fn(params=3)
    issues = detect_smells("", "Python", [fn], [])
    kinds = [i.kind for i in issues]
    assert "long_parameter_list" not in kinds


# ── high complexity ────────────────────────────────────────────────────────

def test_high_complexity_flagged():
    fn = _fn(complexity=15)
    issues = detect_smells("", "Python", [fn], [])
    kinds = [i.kind for i in issues]
    assert "high_complexity" in kinds


def test_low_complexity_ok():
    fn = _fn(complexity=3)
    issues = detect_smells("", "Python", [fn], [])
    kinds = [i.kind for i in issues]
    assert "high_complexity" not in kinds


# ── large class ────────────────────────────────────────────────────────────

def test_large_class_flagged():
    cls = _cls(end_line=400)  # 400 lines > 300
    issues = detect_smells("", "Python", [], [cls])
    kinds = [i.kind for i in issues]
    assert "large_class" in kinds


# ── TODO comments ─────────────────────────────────────────────────────────

def test_todo_comment_detected():
    src = "# TODO: fix this later\nx = 1\n"
    issues = detect_smells(src, "Python", [], [])
    kinds = [i.kind for i in issues]
    assert "todo_comment" in kinds


def test_fixme_comment_detected():
    src = "// FIXME: broken logic\nconst x = 1;\n"
    issues = detect_smells(src, "JavaScript", [], [])
    kinds = [i.kind for i in issues]
    assert "todo_comment" in kinds


# ── deep nesting ───────────────────────────────────────────────────────────

def test_deep_nesting_python():
    src = (
        "def f():\n"
        "    if True:\n"
        "        for i in range(10):\n"
        "            while True:\n"
        "                if True:\n"
        "                    x = 1\n"  # depth 5
    )
    issues = detect_smells(src, "Python", [], [])
    kinds = [i.kind for i in issues]
    assert "deep_nesting" in kinds


def test_no_nesting_smell_shallow():
    src = "def f():\n    if True:\n        x = 1\n"
    issues = detect_smells(src, "Python", [], [])
    kinds = [i.kind for i in issues]
    assert "deep_nesting" not in kinds
