"""Git commit frequency per file (churn analysis)."""

import subprocess
from typing import Dict


def get_file_churn(directory: str) -> Dict[str, int]:
    """Return commit count per relative file path.

    Returns an empty dict if the directory is not a git repo or git is unavailable.
    """
    try:
        result = subprocess.run(
            ["git", "log", "--name-only", "--pretty=format:"],
            cwd=directory,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (subprocess.SubprocessError, FileNotFoundError):
        return {}

    if result.returncode != 0:
        return {}

    churn: Dict[str, int] = {}
    for line in result.stdout.splitlines():
        line = line.strip()
        if line:
            churn[line] = churn.get(line, 0) + 1
    return churn
