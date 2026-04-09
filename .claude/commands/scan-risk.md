# scan-risk

Scan a codebase for technical debt risk by combining git churn + complexity + smells into a ranked danger list.

## Steps

1. Run the scanner with risk analysis:
   ```
   python -m codescanner $ARGUMENTS --risk --output /tmp/scan-risk.json --report /tmp/scan-risk.html -v
   ```
   If no directory is provided in `$ARGUMENTS`, use `.` (current directory).

2. Read `/tmp/scan-risk.json` to get the full results.

3. Present a clear risk summary:
   - The **top 5 highest-risk files** with their risk score, churn count, max complexity, and smell count
   - For each file, explain *why* it's risky (high churn? high complexity? both?)
   - Which file should be addressed **first** and a specific suggestion for how to reduce its risk score

4. Open the HTML report path for the user: `/tmp/scan-risk.html`

## Risk Score Formula

- 35% git churn (how often the file changes — high churn + bugs = danger)
- 35% max cyclomatic complexity (hard to reason about = hard to change safely)
- 15% smell density (code quality signals)
- 15% security issues

A score above 70 is **critical**, 45–70 is **high**, 20–45 is **medium**, below 20 is **low**.
