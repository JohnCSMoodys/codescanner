"""Quality scoring: 0–100 composite score with letter grade."""

from typing import List, Optional, Tuple

from ..models import FileResult


def _grade(score: float) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def score_file(result: FileResult) -> Tuple[float, str]:
    """Return (score, grade). Score is 0–100, grade is A/B/C/D/F."""
    score = 100.0

    total_non_blank = result.code_lines + result.comment_lines
    if total_non_blank > 0:
        comment_ratio = result.comment_lines / total_non_blank
    else:
        comment_ratio = 0.0

    # 1. Comment coverage — up to -15 if near zero
    if comment_ratio < 0.10:
        deduct = 15 * (1.0 - comment_ratio / 0.10)
        score -= deduct

    # 2. Average cyclomatic complexity — up to -25
    if result.functions:
        avg_cc = sum(f.complexity for f in result.functions) / len(result.functions)
        if avg_cc > 5:
            score -= min(25.0, (avg_cc - 5) * 2.5)

    # 3. Smell density — up to -25 (smells per 100 code lines)
    if result.code_lines > 0:
        smell_density = len(result.smells) / result.code_lines * 100
        score -= min(25.0, smell_density * 5)

    # 4. Security issues — up to -40
    severity_weight = {"critical": 15, "high": 8, "medium": 3, "low": 1}
    sec_deduct = sum(severity_weight.get(i.severity, 1) for i in result.security_issues)
    score -= min(40.0, float(sec_deduct))

    # 5. Average function length — up to -10
    if result.functions:
        avg_fn_lines = sum(f.lines for f in result.functions) / len(result.functions)
        if avg_fn_lines > 30:
            score -= min(10.0, (avg_fn_lines - 30) / 10.0)

    score = round(max(0.0, min(100.0, score)), 1)
    return score, _grade(score)


def score_overall(file_results: List[FileResult]) -> Tuple[Optional[float], Optional[str]]:
    """Weighted average by code_lines so tiny files don't dominate."""
    candidates = [
        (r.quality_score, r.code_lines)
        for r in file_results
        if r.quality_score is not None
    ]
    if not candidates:
        return None, None

    total_weight = sum(w for _, w in candidates) or len(candidates)
    avg = sum(s * (w or 1) for s, w in candidates) / total_weight
    avg = round(avg, 1)
    return avg, _grade(avg)
