# Ground Rules — codescanner

Rules encoded from this build session.

## 1. Test on real code after every change

Run the scanner against an actual codebase (e.g. this repo itself) after every non-trivial change:

```bash
python -m codescanner . --report /tmp/report.html -v
```

Reading generated code is not enough to verify correctness.
Real output catches misalignment faster than code review.

## 2. Never load entire file content without a size guard

All file I/O must go through `traversal.iter_files()`, which enforces `MAX_FILE_BYTES = 2 MB`.
Do not open files directly in analysis modules — always receive `content: str` as a parameter.
This prevents memory spikes on binary or generated files.

## 3. AST analysis is Python-only; use regex for everything else

`codescanner.metrics.extract_python()` and `codescanner.analysis.complexity.compute_python_complexity()`
use `ast.parse()`. For all other languages use the regex paths.
Do not attempt `ast.parse()` on non-Python content.

## 4. Smells and security modules must be pure functions

`detect_smells(content, language, functions, classes)` and `scan_security(content, language)`
take data, return lists, and have no side effects.
They must not open files, mutate models, or log to stdout/stderr.

## 5. Keep analysis modules decoupled from the CLI

Analysis modules (`smells`, `security`, `complexity`, `quality`) import only from `..models`.
They must not import from `cli`, `reporter`, or `traversal`.
The CLI wires them together; the modules stay independently testable.

## 6. Commit after each working milestone

Use `git commit` with conventional commit messages after:
- Traversal + metrics working
- Each analysis feature integrated
- Report generation working
- Tests passing

Small commits make it trivial to roll back misalignments.
