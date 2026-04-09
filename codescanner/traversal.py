"""Recursive directory traversal with sensible ignore patterns."""

import os
from pathlib import Path
from typing import Iterator, List, Set

IGNORE_DIRS: Set[str] = {
    # VCS
    ".git", ".hg", ".svn", ".bzr",
    # JS ecosystem
    "node_modules", ".npm", ".yarn", ".pnp",
    # Python
    "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    ".tox", ".nox", ".venv", "venv", "env", ".env",
    "site-packages", "dist-packages", "lib64",
    "eggs", ".eggs",
    # Build outputs
    "dist", "build", ".build", "target", "out", "bin", "obj",
    "_build", ".next", ".nuxt", ".output",
    # Coverage / test artefacts
    "coverage", "htmlcov", ".coverage",
    # IDEs
    ".idea", ".vscode", ".eclipse", ".settings",
    # Infra
    ".terraform", ".serverless", "cdk.out",
    # Misc
    "vendor", "third_party", "external",
    ".DS_Store",
}

IGNORE_FILE_NAMES: Set[str] = {
    ".DS_Store", "Thumbs.db",
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "poetry.lock", "Pipfile.lock", "Cargo.lock", "Gemfile.lock",
    "composer.lock", "go.sum",
}

MAX_FILE_BYTES = 2 * 1024 * 1024  # 2 MB


def _ignore_dir(name: str, extra: List[str]) -> bool:
    if name in IGNORE_DIRS:
        return True
    # Hidden dirs except common CI/config dirs
    if name.startswith(".") and name not in {".github", ".circleci", ".gitlab"}:
        return True
    return name in extra


def iter_files(directory: str, extra_ignore: List[str] = None) -> Iterator[str]:
    """Yield absolute file paths, skipping ignored dirs and oversized files."""
    extra = extra_ignore or []
    root = Path(directory).resolve()

    for dirpath, dirnames, filenames in os.walk(str(root)):
        dirnames[:] = [d for d in dirnames if not _ignore_dir(d, extra)]
        for filename in sorted(filenames):
            if filename in IGNORE_FILE_NAMES:
                continue
            # Skip hidden files
            if filename.startswith("."):
                continue
            full_path = os.path.join(dirpath, filename)
            try:
                if os.path.getsize(full_path) > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            yield full_path
