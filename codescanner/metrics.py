"""Extract LOC, comment/blank counts, functions, and classes from source files."""

import ast
import re
from typing import List, Optional, Tuple

from .languages import get_comment_style
from .models import ClassInfo, FunctionInfo


# ── Line counting ──────────────────────────────────────────────────────────

def count_lines(content: str, language: str) -> Tuple[int, int, int]:
    """Return (code_lines, comment_lines, blank_lines)."""
    single, blk_open, blk_close = get_comment_style(language)
    lines = content.splitlines()

    code = comment = blank = 0
    in_block = False

    for line in lines:
        stripped = line.strip()

        if not stripped:
            blank += 1
            continue

        if in_block:
            comment += 1
            if blk_close and blk_close in stripped:
                in_block = False
            continue

        if blk_open and stripped.startswith(blk_open):
            comment += 1
            if blk_close and blk_close in stripped[len(blk_open):]:
                pass  # single-line block comment — stays closed
            else:
                in_block = True
            continue

        if single and stripped.startswith(single):
            comment += 1
            continue

        # Inline block comment after code
        if blk_open and blk_open in stripped:
            code += 1
            idx = stripped.index(blk_open)
            tail = stripped[idx + len(blk_open):]
            if blk_close and blk_close not in tail:
                in_block = True
            continue

        code += 1

    return code, comment, blank


# ── Python AST extraction ──────────────────────────────────────────────────

def _python_end_line(node: ast.AST, fallback: int) -> int:
    return getattr(node, "end_lineno", fallback)


def extract_python(
    content: str,
) -> Tuple[List[FunctionInfo], List[ClassInfo], Optional[str]]:
    try:
        tree = ast.parse(content)
    except SyntaxError as exc:
        return [], [], str(exc)

    functions: List[FunctionInfo] = []
    classes: List[ClassInfo] = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            params = (
                len(args.posonlyargs)
                + len(args.args)
                + len(args.kwonlyargs)
                + (1 if args.vararg else 0)
                + (1 if args.kwarg else 0)
            )
            functions.append(
                FunctionInfo(
                    name=node.name,
                    line=node.lineno,
                    end_line=_python_end_line(node, node.lineno),
                    params=params,
                )
            )
        elif isinstance(node, ast.ClassDef):
            method_count = sum(
                1
                for n in node.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            )
            classes.append(
                ClassInfo(
                    name=node.name,
                    line=node.lineno,
                    end_line=_python_end_line(node, node.lineno),
                    method_count=method_count,
                )
            )

    return functions, classes, None


# ── Regex-based extraction (non-Python) ───────────────────────────────────

_FUNC_RE: dict = {
    "JavaScript": re.compile(
        r"(?:^|\s)(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)"
        r"|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>"
        r"|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?function\s*\(([^)]*)\)",
        re.MULTILINE,
    ),
    "TypeScript": re.compile(
        r"(?:^|\s)(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)"
        r"|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>"
        r"|(?:public|private|protected|static|async|\s)+(\w+)\s*\(([^)]*)\)\s*(?::\s*\S+)?\s*\{",
        re.MULTILINE,
    ),
    "Java": re.compile(
        r"(?:public|private|protected|static|final|native|synchronized|abstract|transient|\s)+"
        r"(?:\w[\w<>\[\],\s]*\s+)?(\w+)\s*\(([^)]*)\)\s*(?:throws\s+[\w,\s]+)?\s*\{",
        re.MULTILINE,
    ),
    "Go": re.compile(r"func\s+(?:\(\w+\s+\*?\w+\)\s+)?(\w+)\s*\(([^)]*)\)"),
    "Ruby": re.compile(r"^\s*def\s+(\w+)\s*(?:\(([^)]*)\))?", re.MULTILINE),
    "PHP": re.compile(r"function\s+(\w+)\s*\(([^)]*)\)"),
    "C": re.compile(r"^\w[\w\s\*]+\s+(\w+)\s*\(([^)]*)\)\s*\{", re.MULTILINE),
    "C++": re.compile(r"^\w[\w\s\*:~]+\s+(\w+)\s*\(([^)]*)\)\s*(?:const\s*)?\{", re.MULTILINE),
    "C#": re.compile(
        r"(?:public|private|protected|internal|static|virtual|override|abstract|async|\s)+"
        r"(?:\w[\w<>\[\],\s]*\s+)?(\w+)\s*\(([^)]*)\)\s*\{",
        re.MULTILINE,
    ),
    "Rust": re.compile(r"(?:pub\s+)?(?:async\s+)?fn\s+(\w+)\s*\(([^)]*)\)"),
    "Swift": re.compile(r"func\s+(\w+)\s*\(([^)]*)\)"),
    "Kotlin": re.compile(r"(?:fun\s+)(\w+)\s*\(([^)]*)\)"),
    "Scala": re.compile(r"def\s+(\w+)\s*\(([^)]*)\)"),
    "Shell": re.compile(r"^(?:function\s+)?(\w+)\s*\(\s*\)\s*\{", re.MULTILINE),
    "Dart": re.compile(r"(?:\w[\w<>\[\],\s]*\s+)?(\w+)\s*\(([^)]*)\)\s*(?:async\s*)?\{"),
}

_CLASS_RE: dict = {
    "JavaScript": re.compile(r"class\s+(\w+)"),
    "TypeScript": re.compile(r"class\s+(\w+)"),
    "Java": re.compile(r"(?:public\s+)?(?:abstract\s+|final\s+)?(?:class|interface|enum)\s+(\w+)"),
    "Ruby": re.compile(r"^\s*class\s+(\w+)", re.MULTILINE),
    "PHP": re.compile(r"(?:abstract\s+)?class\s+(\w+)"),
    "C++": re.compile(r"\b(?:class|struct)\s+(\w+)"),
    "C#": re.compile(r"(?:public\s+)?(?:abstract\s+|static\s+|sealed\s+)?(?:class|struct|interface|enum)\s+(\w+)"),
    "Rust": re.compile(r"\bstruct\s+(\w+)|\bimpl\s+(\w+)"),
    "Swift": re.compile(r"\b(?:class|struct|enum|protocol)\s+(\w+)"),
    "Kotlin": re.compile(r"(?:data\s+|sealed\s+|abstract\s+)?class\s+(\w+)"),
    "Scala": re.compile(r"(?:case\s+|abstract\s+)?class\s+(\w+)"),
    "Go": re.compile(r"type\s+(\w+)\s+struct"),
    "Dart": re.compile(r"\bclass\s+(\w+)"),
}


def _param_count(params_str: str) -> int:
    if not params_str or not params_str.strip():
        return 0
    return len([p for p in params_str.split(",") if p.strip()])


def extract_generic(
    content: str, language: str
) -> Tuple[List[FunctionInfo], List[ClassInfo]]:
    lines = content.splitlines()
    line_starts = [0]
    for ln in lines:
        line_starts.append(line_starts[-1] + len(ln) + 1)

    def offset_to_line(offset: int) -> int:
        lo, hi = 0, len(line_starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if line_starts[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1  # 1-based

    functions: List[FunctionInfo] = []
    classes: List[ClassInfo] = []

    func_re = _FUNC_RE.get(language)
    class_re = _CLASS_RE.get(language)

    if func_re:
        for m in func_re.finditer(content):
            name = next((g for g in m.groups() if g), "<anonymous>")
            groups = m.groups()
            # Heuristic: param group is usually the second non-None group
            param_str = ""
            for i, g in enumerate(groups):
                if g and g == name and i + 1 < len(groups) and groups[i + 1] is not None:
                    param_str = groups[i + 1]
                    break
            lineno = offset_to_line(m.start())
            functions.append(
                FunctionInfo(
                    name=name,
                    line=lineno,
                    end_line=lineno,
                    params=_param_count(param_str),
                )
            )

    if class_re:
        for m in class_re.finditer(content):
            name = next((g for g in m.groups() if g), "<unnamed>")
            lineno = offset_to_line(m.start())
            classes.append(
                ClassInfo(name=name, line=lineno, end_line=lineno, method_count=0)
            )

    return functions, classes


def extract_functions_classes(
    content: str, language: str
) -> Tuple[List[FunctionInfo], List[ClassInfo], Optional[str]]:
    if language == "Python":
        return extract_python(content)
    funcs, classes = extract_generic(content, language)
    return funcs, classes, None
