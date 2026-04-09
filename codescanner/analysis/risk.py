"""Risk score computation combining complexity, churn, and code quality signals."""

from ..models import FileResult


def compute_risk_score(fr: FileResult, churn: int) -> float:
    """Return a 0–100 risk score. Higher = more likely to cause bugs.

    Weights:
      35% git churn   (normalized, cap at 50 commits)
      35% max complexity (normalized, cap at 30)
      15% smell density (normalized, cap at 10 smells)
      15% security issues (normalized, cap at 5)
    """
    churn_score = min(churn / 50.0, 1.0)

    if fr.functions:
        max_cx = max(f.complexity for f in fr.functions)
    else:
        max_cx = 0
    complexity_score = min(max_cx / 30.0, 1.0)

    smell_score = min(len(fr.smells) / 10.0, 1.0)
    security_score = min(len(fr.security_issues) / 5.0, 1.0)

    raw = (
        churn_score * 0.35
        + complexity_score * 0.35
        + smell_score * 0.15
        + security_score * 0.15
    )
    return round(raw * 100, 1)


def risk_label(score: float) -> str:
    if score >= 70:
        return "critical"
    if score >= 45:
        return "high"
    if score >= 20:
        return "medium"
    return "low"
