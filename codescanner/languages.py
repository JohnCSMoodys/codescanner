"""Language detection by file extension."""

import os
from typing import Optional, Tuple

EXTENSION_MAP: dict = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".go": "Go",
    ".rb": "Ruby",
    ".php": "PHP",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".hxx": "C++",
    ".cs": "C#",
    ".rs": "Rust",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".scala": "Scala",
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".fish": "Shell",
    ".sql": "SQL",
    ".r": "R",
    ".R": "R",
    ".lua": "Lua",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".erl": "Erlang",
    ".hs": "Haskell",
    ".ml": "OCaml",
    ".mli": "OCaml",
    ".dart": "Dart",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".css": "CSS",
    ".scss": "SCSS",
    ".sass": "SCSS",
    ".less": "Less",
    ".html": "HTML",
    ".htm": "HTML",
    ".xml": "XML",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".json": "JSON",
    ".tf": "Terraform",
    ".hcl": "HCL",
    ".proto": "Protobuf",
}

# (single_line_prefix, block_open, block_close)
COMMENT_STYLES: dict = {
    "Python":      ("#", '"""', '"""'),
    "JavaScript":  ("//", "/*", "*/"),
    "TypeScript":  ("//", "/*", "*/"),
    "Java":        ("//", "/*", "*/"),
    "Go":          ("//", "/*", "*/"),
    "Ruby":        ("#", "=begin", "=end"),
    "PHP":         ("//", "/*", "*/"),
    "C":           ("//", "/*", "*/"),
    "C++":         ("//", "/*", "*/"),
    "C#":          ("//", "/*", "*/"),
    "Rust":        ("//", "/*", "*/"),
    "Swift":       ("//", "/*", "*/"),
    "Kotlin":      ("//", "/*", "*/"),
    "Scala":       ("//", "/*", "*/"),
    "Shell":       ("#", None, None),
    "SQL":         ("--", "/*", "*/"),
    "R":           ("#", None, None),
    "Lua":         ("--", "--[[", "]]"),
    "Elixir":      ("#", None, None),
    "Erlang":      ("%", None, None),
    "Haskell":     ("--", "{-", "-}"),
    "SCSS":        ("//", "/*", "*/"),
    "Less":        ("//", "/*", "*/"),
    "CSS":         (None, "/*", "*/"),
    "HTML":        (None, "<!--", "-->"),
    "XML":         (None, "<!--", "-->"),
    "YAML":        ("#", None, None),
    "TOML":        ("#", None, None),
    "Terraform":   ("#", "/*", "*/"),
    "HCL":         ("#", "/*", "*/"),
    "Vue":         ("//", "<!--", "-->"),
    "Dart":        ("//", "/*", "*/"),
    "Protobuf":    ("//", "/*", "*/"),
}


def detect_language(file_path: str) -> Optional[str]:
    """Return language name or None if unrecognised."""
    _, ext = os.path.splitext(file_path)
    # Try exact case first (handles .R vs .r)
    return EXTENSION_MAP.get(ext) or EXTENSION_MAP.get(ext.lower())


def get_comment_style(language: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Return (single_line_prefix, block_open, block_close)."""
    return COMMENT_STYLES.get(language, (None, None, None))
