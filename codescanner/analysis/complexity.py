"""Cyclomatic complexity — AST-based for Python, regex heuristic for others."""

import ast
import re
from typing import List

from ..models import FunctionInfo

_COMPLEXITY_NODES = (
    ast.If,
    ast.While,
    ast.For,
    ast.ExceptHandler,
    ast.With,
    ast.AsyncFor,
    ast.AsyncWith,
    ast.comprehension,
    ast.Assert,
)

_DECISION_RE = re.compile(
    r"\b(if|else\s+if|elif|while|for|case|catch|except|rescue)\b"
    r"|(\&\&|\|\||and\b|or\b)"
)


def _ast_complexity(func_node: ast.AST) -> int:
    """Count cyclomatic complexity via AST walk of a single function node."""
    complexity = 1
    for node in ast.walk(func_node):
        if node is func_node:
            continue
        if isinstance(node, _COMPLEXITY_NODES):
            complexity += 1
        elif isinstance(node, ast.BoolOp):
            # Each extra operand in `and`/`or` adds a branch
            complexity += len(node.values) - 1
    return complexity


def compute_python_complexity(content: str, functions: List[FunctionInfo]) -> None:
    """Mutate FunctionInfo.complexity in-place for Python files."""
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return

    # Build lookup: (name, lineno) → FunctionInfo
    lookup = {(f.name, f.line): f for f in functions}

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            key = (node.name, node.lineno)
            if key in lookup:
                lookup[key].complexity = _ast_complexity(node)


def compute_regex_complexity(content: str, functions: List[FunctionInfo]) -> None:
    """Estimate complexity for non-Python languages via decision-point counting."""
    source_lines = content.splitlines()

    for func in functions:
        start = func.line - 1
        # If we know the end_line, use it; otherwise scan up to 60 lines forward
        end = func.end_line if func.end_line > func.line else min(func.line + 60, len(source_lines))
        body = "\n".join(source_lines[start:end])
        decisions = len(_DECISION_RE.findall(body))
        func.complexity = 1 + decisions


def compute_complexity(content: str, language: str, functions: List[FunctionInfo]) -> None:
    """Dispatch to the right complexity calculator."""
    if language == "Python":
        compute_python_complexity(content, functions)
    else:
        compute_regex_complexity(content, functions)
