# Design Document — codescanner

## Interface

```
codescanner <directory> [options]

Options:
  --output, -o FILE          Write JSON to FILE (default: stdout)
  --report, -r FILE          Write HTML report to FILE
  --ignore DIR               Extra directory names to skip (repeatable)
  --complexity-threshold N   Cyclomatic complexity smell threshold (default: 10)
  --no-security              Skip security scanning
  --no-smells                Skip code smell detection
  --verbose, -v              Print progress to stderr
  --version                  Show version and exit
```

## JSON Output Shape

```json
{
  "directory": "/path/to/repo",
  "summary": {
    "total_files": 42,
    "files_by_language": { "Python": 30, "JavaScript": 12 },
    "total_lines": 8400,
    "code_lines": 5900,
    "comment_lines": 1200,
    "blank_lines": 1300,
    "total_functions": 310,
    "total_classes": 45,
    "total_smells": 17,
    "total_security_issues": 3,
    "overall_quality_score": 82.4,
    "overall_quality_grade": "B"
  },
  "files": [
    {
      "path": "/path/to/repo/src/main.py",
      "language": "Python",
      "metrics": { "total_lines": 200, "code_lines": 140, ... },
      "functions": [{ "name": "parse", "line": 12, "lines": 18, "params": 2, "complexity": 4 }],
      "classes": [{ "name": "Scanner", "line": 1, "lines": 120, "methods": 6 }],
      "smells": [{ "kind": "long_function", "message": "...", "line": 80, "severity": "medium" }],
      "security_issues": [],
      "quality_score": 88.5,
      "quality_grade": "B"
    }
  ]
}
```

## Architecture

```
codescanner/
├── cli.py            — argparse entry point; wires all modules together
├── traversal.py      — os.walk with ignore patterns; yields file paths
├── languages.py      — extension → language name; language → comment style
├── metrics.py        — LOC counter; AST (Python) + regex function/class extractor
├── models.py         — dataclasses: FunctionInfo, ClassInfo, FileResult, ScanResult
├── reporter.py       — JSON serialiser; self-contained HTML report generator
└── analysis/
    ├── complexity.py — cyclomatic complexity (AST for Python, regex for others)
    ├── smells.py     — long fn / deep nesting / long params / TODO comments
    ├── security.py   — hardcoded secrets + dangerous API call patterns
    └── quality.py    — 0–100 score: comment ratio, complexity, smell density, security
```

## Key Decisions

### Python AST for Python; regex for everything else
`ast.parse()` gives exact line ranges, accurate param counts, and correct nesting depth.
For other languages, regex provides good-enough signal without adding language-specific parsers.
This avoids heavy dependencies (tree-sitter, etc.) while keeping Python analysis accurate.

### Pure-function analysis modules
Each analysis function takes `(content: str, language: str, ...)` and returns a list.
No file I/O, no global state. This makes each module independently testable and composable.

### Size-guarded traversal
Files over 2 MB are skipped at traversal time. This prevents accidental processing of
build artefacts, lock files, or binary blobs that pass the extension filter.

### Quality score components (weights)
| Component           | Max deduction | Rationale |
|---------------------|---------------|-----------|
| Comment coverage    | −15           | Undocumented code is harder to maintain |
| Avg CC              | −25           | Complexity directly correlates with defect rate |
| Smell density       | −25           | High smell count signals structural debt |
| Security issues     | −40           | Security bugs are the highest-severity outcome |
| Avg function length | −10           | Long functions resist testing and review |

### HTML report — self-contained, no CDN
The HTML report uses inline CSS only. No JavaScript frameworks, no CDN dependencies.
It opens in any browser offline and can be committed as a CI artefact.

## Supported Languages

Python, JavaScript, TypeScript, Java, Go, Ruby, PHP, C, C++, C#, Rust, Swift,
Kotlin, Scala, Shell, SQL, R, Lua, Elixir, Erlang, Haskell, OCaml, Dart, Vue,
Svelte, CSS, SCSS, Less, HTML, XML, YAML, TOML, JSON, Terraform, HCL, Protobuf.
