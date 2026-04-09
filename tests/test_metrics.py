"""Tests for line counting and function/class extraction."""

import pytest
from codescanner.metrics import count_lines, extract_functions_classes


# ── count_lines ────────────────────────────────────────────────────────────

def test_count_lines_python_basic():
    src = "x = 1\n# comment\n\ny = 2\n"
    code, comments, blanks = count_lines(src, "Python")
    assert code == 2
    assert comments == 1
    assert blanks == 1


def test_count_lines_python_block_comment():
    src = '"""docstring line 1\nline 2\n"""\nx = 1\n'
    code, comments, blanks = count_lines(src, "Python")
    assert comments >= 2
    assert code >= 1


def test_count_lines_js_inline_comment():
    src = "const x = 1; // inline\nlet y = 2;\n"
    code, comments, blanks = count_lines(src, "JavaScript")
    # Line with code + inline comment counts as code
    assert code == 2
    assert comments == 0


def test_count_lines_all_blank():
    src = "\n\n\n"
    code, comments, blanks = count_lines(src, "Python")
    assert code == 0
    assert comments == 0
    assert blanks == 3


def test_count_lines_js_block_comment():
    src = "/* start\n   middle\n   end */\nconst x = 1;\n"
    code, comments, blanks = count_lines(src, "JavaScript")
    assert comments == 3
    assert code == 1


# ── extract_functions_classes ──────────────────────────────────────────────

def test_extract_python_functions():
    src = "def foo(a, b):\n    return a + b\n\ndef bar():\n    pass\n"
    fns, cls, err = extract_functions_classes(src, "Python")
    assert err is None
    assert len(fns) == 2
    names = {f.name for f in fns}
    assert "foo" in names
    assert "bar" in names


def test_extract_python_function_params():
    src = "def greet(name, greeting='Hello', *args, **kwargs):\n    pass\n"
    fns, _, _ = extract_functions_classes(src, "Python")
    assert len(fns) == 1
    assert fns[0].params == 4  # name, greeting, *args, **kwargs


def test_extract_python_class():
    src = (
        "class MyClass:\n"
        "    def __init__(self):\n"
        "        pass\n"
        "    def method(self):\n"
        "        pass\n"
    )
    fns, cls, err = extract_functions_classes(src, "Python")
    assert err is None
    assert len(cls) == 1
    assert cls[0].name == "MyClass"
    assert cls[0].method_count == 2


def test_extract_python_syntax_error():
    src = "def broken(\n"
    fns, cls, err = extract_functions_classes(src, "Python")
    assert err is not None
    assert fns == []
    assert cls == []


def test_extract_python_async_function():
    src = "async def fetch(url):\n    pass\n"
    fns, _, _ = extract_functions_classes(src, "Python")
    assert len(fns) == 1
    assert fns[0].name == "fetch"


def test_extract_go_functions():
    src = "func Add(a int, b int) int {\n    return a + b\n}\n"
    fns, cls, err = extract_functions_classes(src, "Go")
    assert err is None
    assert any(f.name == "Add" for f in fns)


def test_extract_ruby_functions():
    src = "def hello(name)\n  puts name\nend\n"
    fns, _, _ = extract_functions_classes(src, "Ruby")
    assert any(f.name == "hello" for f in fns)
