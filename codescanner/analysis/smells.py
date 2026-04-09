"""Code smell detection: long functions, deep nesting, long parameter lists, TODOs."""

import ast
import re
from typing import List

from ..models import ClassInfo, FunctionInfo, SmellIssue

MAX_FUNCTION_LINES = 50
MAX_CLASS_LINES = 300
MAX_PARAMS = 5
MAX_COMPLEXITY = 10
MAX_NESTING_DEPTH = 4

_TODO_RE = re.compile(r"\b(TODO|FIXME|HACK|XXX|BUG)\b", re.IGNORECASE)

_NESTING_NODES = (
    ast.If,
    ast.For,
    ast.While,
    ast.With,
    ast.Try,
    ast.AsyncFor,
    ast.AsyncWith,
    ast.ExceptHandler,
)


# ── Shared helpers ─────────────────────────────────────────────────────────

def _smell_todos(content: str) -> List[SmellIssue]:
    issues = []
    for i, line in enumerate(content.splitlines(), 1):
        m = _TODO_RE.search(line)
        if m:
            issues.append(
                SmellIssue(
                    kind="todo_comment",
                    message=f"{m.group(1)}: {line.strip()[:80]}",
                    line=i,
                    severity="low",
                )
            )
    return issues


def _smell_functions(functions: List[FunctionInfo]) -> List[SmellIssue]:
    issues = []
    for f in functions:
        if f.lines > MAX_FUNCTION_LINES:
            issues.append(
                SmellIssue(
                    kind="long_function",
                    message=(
                        f"'{f.name}' is {f.lines} lines "
                        f"(threshold: {MAX_FUNCTION_LINES})"
                    ),
                    line=f.line,
                    severity="medium",
                )
            )
        if f.params > MAX_PARAMS:
            issues.append(
                SmellIssue(
                    kind="long_parameter_list",
                    message=(
                        f"'{f.name}' has {f.params} params "
                        f"(threshold: {MAX_PARAMS})"
                    ),
                    line=f.line,
                    severity="medium",
                )
            )
        if f.complexity > MAX_COMPLEXITY:
            issues.append(
                SmellIssue(
                    kind="high_complexity",
                    message=(
                        f"'{f.name}' complexity={f.complexity} "
                        f"(threshold: {MAX_COMPLEXITY})"
                    ),
                    line=f.line,
                    severity="high",
                )
            )
    return issues


def _smell_classes(classes: List[ClassInfo]) -> List[SmellIssue]:
    issues = []
    for c in classes:
        if c.lines > MAX_CLASS_LINES:
            issues.append(
                SmellIssue(
                    kind="large_class",
                    message=(
                        f"'{c.name}' is {c.lines} lines "
                        f"(threshold: {MAX_CLASS_LINES})"
                    ),
                    line=c.line,
                    severity="medium",
                )
            )
    return issues


# ── Python AST nesting check ───────────────────────────────────────────────

def _check_ast_nesting(tree: ast.AST) -> List[SmellIssue]:
    issues: List[SmellIssue] = []
    seen_lines: set = set()

    def _walk(node: ast.AST, depth: int) -> None:
        if depth >= MAX_NESTING_DEPTH:
            lineno = getattr(node, "lineno", 0)
            if lineno not in seen_lines:
                seen_lines.add(lineno)
                issues.append(
                    SmellIssue(
                        kind="deep_nesting",
                        message=f"Nesting depth {depth} exceeds {MAX_NESTING_DEPTH}",
                        line=lineno,
                        severity="medium",
                    )
                )
            return  # don't recurse deeper to suppress cascading reports
        for child in ast.iter_child_nodes(node):
            if isinstance(child, _NESTING_NODES):
                _walk(child, depth + 1)
            else:
                _walk(child, depth)

    _walk(tree, 0)
    return issues


# ── Indentation-based nesting heuristic (non-Python) ─────────────────────

def _check_indent_nesting(content: str) -> List[SmellIssue]:
    issues: List[SmellIssue] = []
    seen_lines: set = set()

    for i, line in enumerate(content.splitlines(), 1):
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip("\t "))
        # Treat each tab as 4 spaces
        spaces = sum(4 if c == "\t" else 1 for c in line[:indent])
        depth = spaces // 4
        if depth > MAX_NESTING_DEPTH and i not in seen_lines:
            seen_lines.add(i)
            issues.append(
                SmellIssue(
                    kind="deep_nesting",
                    message=f"Estimated nesting depth ~{depth} (threshold: {MAX_NESTING_DEPTH})",
                    line=i,
                    severity="medium",
                )
            )
    return issues


# ── Public API ─────────────────────────────────────────────────────────────

def detect_smells(
    content: str,
    language: str,
    functions: List[FunctionInfo],
    classes: List[ClassInfo],
) -> List[SmellIssue]:
    issues: List[SmellIssue] = []
    issues.extend(_smell_functions(functions))
    issues.extend(_smell_classes(classes))
    issues.extend(_smell_todos(content))

    if language == "Python":
        try:
            tree = ast.parse(content)
            issues.extend(_check_ast_nesting(tree))
        except SyntaxError:
            issues.extend(_check_indent_nesting(content))
    else:
        issues.extend(_check_indent_nesting(content))

    return issues
