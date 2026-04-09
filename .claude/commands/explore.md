# explore

Natural language explorer for your codebase. Ask anything about your code in plain English.

## Steps

1. Run the scanner to get fresh data:
   ```
   python -m codescanner . --risk --output /tmp/scan-explore.json -v
   ```

2. Read `/tmp/scan-explore.json` to load the full scan results into context.

3. Answer the user's question from `$ARGUMENTS` using the scan data.

## Example questions and how to answer them

- **"Which files are most complex?"**
  → Sort files by max function complexity, show top 5 with file name and max complexity value.

- **"Show me all security issues"**
  → List every `security_issues` entry across all files, grouped by severity (critical first).

- **"What's my worst file?"**
  → File with the lowest `quality_score`. Explain all the issues contributing to its low score.

- **"Which files have the most TODO comments?"**
  → Filter smells where `kind == "todo_fixme"`, group by file, sort by count.

- **"What languages do I use?"**
  → Show `files_by_language` from the summary with file counts and percentages.

- **"Which file will cause my next bug?"**
  → Sort by `risk_score` descending, explain the top result using churn + complexity data.

- **"How healthy is my codebase?"**
  → Summarize: overall grade, total smells, security issues, riskiest file, and one actionable recommendation.

- **"Show me the most complex function"**
  → Scan all files' `functions` arrays, find the one with the highest `complexity` value.

If `$ARGUMENTS` is empty, ask: "What would you like to know about your codebase?"

Always cite specific file names, line numbers, and metric values from the JSON — no vague claims.
