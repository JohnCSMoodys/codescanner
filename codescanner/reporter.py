"""Generate JSON and HTML reports from ScanResult."""

import json
import os
from datetime import datetime
from typing import Optional

from .models import ScanResult

# ── JSON ───────────────────────────────────────────────────────────────────

def write_json(result: ScanResult, output_path: Optional[str]) -> str:
    data = json.dumps(result.to_dict(), indent=2)
    if output_path:
        with open(output_path, "w", encoding="utf-8") as fh:
            fh.write(data)
    return data


# ── HTML ───────────────────────────────────────────────────────────────────

_SEVERITY_COLOR = {
    "critical": "#dc2626",
    "high":     "#ea580c",
    "medium":   "#d97706",
    "low":      "#65a30d",
}

_RISK_COLOR = {
    "critical": "#dc2626",
    "high":     "#ea580c",
    "medium":   "#d97706",
    "low":      "#65a30d",
}

_GRADE_COLOR = {
    "A": "#16a34a",
    "B": "#65a30d",
    "C": "#d97706",
    "D": "#ea580c",
    "F": "#dc2626",
}


def _score_bar(score: Optional[float], grade: Optional[str]) -> str:
    if score is None:
        return "<span style='color:#888'>N/A</span>"
    color = _GRADE_COLOR.get(grade or "F", "#888")
    return (
        f"<span style='font-weight:700;color:{color}'>{grade}</span> "
        f"<span style='font-size:0.85em;color:#555'>{score}</span>"
    )


def _badge(severity: str) -> str:
    color = _SEVERITY_COLOR.get(severity, "#888")
    return (
        f"<span style='background:{color};color:#fff;"
        f"padding:1px 6px;border-radius:3px;font-size:0.78em;"
        f"font-weight:600'>{severity.upper()}</span>"
    )


def _lang_bar_chart(files_by_language: dict) -> str:
    total = sum(files_by_language.values()) or 1
    colors = [
        "#3b82f6","#10b981","#f59e0b","#ef4444","#8b5cf6",
        "#06b6d4","#84cc16","#f97316","#ec4899","#6366f1",
    ]
    rows = []
    for idx, (lang, count) in enumerate(
        sorted(files_by_language.items(), key=lambda x: -x[1])
    ):
        pct = count / total * 100
        color = colors[idx % len(colors)]
        rows.append(
            f"<tr>"
            f"<td style='padding:4px 8px;width:120px'>{lang}</td>"
            f"<td style='padding:4px 8px'>"
            f"<div style='background:#e5e7eb;border-radius:4px;height:14px;width:100%'>"
            f"<div style='background:{color};border-radius:4px;height:14px;width:{pct:.1f}%'></div>"
            f"</div></td>"
            f"<td style='padding:4px 8px;width:60px;text-align:right'>{count}</td>"
            f"<td style='padding:4px 8px;width:60px;text-align:right'>{pct:.1f}%</td>"
            f"</tr>"
        )
    return (
        "<table style='border-collapse:collapse;width:100%'>"
        + "".join(rows)
        + "</table>"
    )


def _top_issues(result: ScanResult, limit: int = 20) -> str:
    all_issues = []
    for fr in result.files:
        rel = os.path.relpath(fr.path, result.directory)
        for si in fr.security_issues:
            all_issues.append((si.severity, "security", rel, si.line, si.message))
        for sm in fr.smells:
            all_issues.append((sm.severity, "smell", rel, sm.line, sm.message))

    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    all_issues.sort(key=lambda x: order.get(x[0], 4))
    all_issues = all_issues[:limit]

    if not all_issues:
        return "<p style='color:#888'>No issues found.</p>"

    rows = "".join(
        f"<tr>"
        f"<td style='padding:5px 8px'>{_badge(sev)}</td>"
        f"<td style='padding:5px 8px;color:#555'>{kind}</td>"
        f"<td style='padding:5px 8px;font-family:monospace;font-size:0.85em'>"
        f"{path}:{line}</td>"
        f"<td style='padding:5px 8px;font-size:0.88em'>{msg}</td>"
        f"</tr>"
        for sev, kind, path, line, msg in all_issues
    )
    return (
        "<table style='border-collapse:collapse;width:100%'>"
        "<thead><tr style='background:#f3f4f6'>"
        "<th style='padding:6px 8px;text-align:left'>Severity</th>"
        "<th style='padding:6px 8px;text-align:left'>Type</th>"
        "<th style='padding:6px 8px;text-align:left'>Location</th>"
        "<th style='padding:6px 8px;text-align:left'>Message</th>"
        "</tr></thead><tbody>"
        + rows
        + "</tbody></table>"
    )


def _risk_badge(label: str, score: float) -> str:
    color = _RISK_COLOR.get(label, "#888")
    return (
        f"<span style='color:{color};font-weight:700'>{score}</span> "
        f"<span style='font-size:0.78em;color:{color}'>{label.upper()}</span>"
    )


def _risk_table(result: ScanResult) -> str:
    risky = [f for f in result.files if f.risk_score is not None]
    if not risky:
        return "<p style='color:#888'>No risk data — run with <code>--risk</code> flag.</p>"
    risky.sort(key=lambda f: -(f.risk_score or 0))

    rows = []
    for fr in risky[:15]:
        rel = os.path.relpath(fr.path, result.directory)
        max_cx = max((fn.complexity for fn in fr.functions), default=0)
        rows.append(
            f"<tr style='border-bottom:1px solid #e5e7eb'>"
            f"<td style='padding:6px 10px;font-family:monospace;font-size:0.82em'>{rel}</td>"
            f"<td style='padding:6px 10px;text-align:center'>"
            f"{_risk_badge(fr.risk_label or 'low', fr.risk_score or 0)}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{fr.churn}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{max_cx}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{len(fr.smells)}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{len(fr.security_issues)}</td>"
            f"</tr>"
        )
    return (
        "<table style='border-collapse:collapse;width:100%;font-size:0.88em'>"
        "<thead><tr style='background:#f3f4f6;font-size:0.82em'>"
        "<th style='padding:7px 10px;text-align:left'>File</th>"
        "<th style='padding:7px 10px;text-align:center'>Risk</th>"
        "<th style='padding:7px 10px;text-align:right'>Churn</th>"
        "<th style='padding:7px 10px;text-align:right'>Max Complexity</th>"
        "<th style='padding:7px 10px;text-align:right'>Smells</th>"
        "<th style='padding:7px 10px;text-align:right'>Security</th>"
        "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table>"
    )


def _file_table(result: ScanResult) -> str:
    has_risk = any(f.risk_score is not None for f in result.files)
    rows = []
    for fr in sorted(result.files, key=lambda f: -(f.quality_score or 100)):
        rel = os.path.relpath(fr.path, result.directory)
        sec_counts = {}
        for si in fr.security_issues:
            sec_counts[si.severity] = sec_counts.get(si.severity, 0) + 1
        sec_html = " ".join(
            f"<span style='color:{_SEVERITY_COLOR.get(s,'#888')};font-weight:600'>"
            f"{c}×{s[0].upper()}</span>"
            for s, c in sorted(sec_counts.items(), key=lambda x: x[0])
        ) or "—"

        risk_cell = ""
        if has_risk:
            if fr.risk_score is not None:
                risk_cell = (
                    f"<td style='padding:6px 10px;text-align:center'>"
                    f"{_risk_badge(fr.risk_label or 'low', fr.risk_score)}</td>"
                )
            else:
                risk_cell = "<td style='padding:6px 10px;text-align:center'>—</td>"

        rows.append(
            f"<tr style='border-bottom:1px solid #e5e7eb'>"
            f"<td style='padding:6px 10px;font-family:monospace;font-size:0.82em'>{rel}</td>"
            f"<td style='padding:6px 10px'>{fr.language}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{fr.total_lines}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{fr.code_lines}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{len(fr.functions)}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{len(fr.classes)}</td>"
            f"<td style='padding:6px 10px;text-align:right'>{len(fr.smells)}</td>"
            f"<td style='padding:6px 10px'>{sec_html}</td>"
            f"<td style='padding:6px 10px;text-align:center'>"
            f"{_score_bar(fr.quality_score, fr.quality_grade)}</td>"
            + risk_cell
            + f"</tr>"
        )

    risk_header = (
        "<th style='padding:7px 10px;text-align:center'>Risk</th>"
        if has_risk else ""
    )
    return (
        "<table style='border-collapse:collapse;width:100%;font-size:0.88em'>"
        "<thead><tr style='background:#f3f4f6;font-size:0.82em'>"
        "<th style='padding:7px 10px;text-align:left'>File</th>"
        "<th style='padding:7px 10px;text-align:left'>Lang</th>"
        "<th style='padding:7px 10px;text-align:right'>Lines</th>"
        "<th style='padding:7px 10px;text-align:right'>Code</th>"
        "<th style='padding:7px 10px;text-align:right'>Fns</th>"
        "<th style='padding:7px 10px;text-align:right'>Cls</th>"
        "<th style='padding:7px 10px;text-align:right'>Smells</th>"
        "<th style='padding:7px 10px;text-align:left'>Security</th>"
        "<th style='padding:7px 10px;text-align:center'>Score</th>"
        + risk_header
        + "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table>"
    )


def _card(title: str, value: str, sub: str = "") -> str:
    return (
        f"<div style='background:#fff;border:1px solid #e5e7eb;border-radius:8px;"
        f"padding:18px 22px;min-width:130px;flex:1'>"
        f"<div style='font-size:0.78em;color:#6b7280;text-transform:uppercase;"
        f"letter-spacing:.06em;margin-bottom:4px'>{title}</div>"
        f"<div style='font-size:1.8em;font-weight:700;color:#111'>{value}</div>"
        f"<div style='font-size:0.8em;color:#6b7280;margin-top:2px'>{sub}</div>"
        f"</div>"
    )


def write_html(result: ScanResult, output_path: str) -> None:
    s = result.summary if hasattr(result, "summary") else None
    scan_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    grade = result.overall_quality_grade or "?"
    grade_color = _GRADE_COLOR.get(grade, "#888")
    score_val = result.overall_quality_score
    score_display = f"{score_val}/100" if score_val is not None else "N/A"
    comment_pct = (
        round(result.comment_lines / max(result.total_lines, 1) * 100, 1)
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Code Scanner Report — {os.path.basename(result.directory)}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; }}
  body {{ font-family: system-ui, -apple-system, sans-serif; margin: 0;
         background: #f9fafb; color: #111; }}
  .wrap {{ max-width: 1100px; margin: 0 auto; padding: 28px 20px; }}
  h1 {{ font-size: 1.4em; font-weight: 700; margin: 0 0 4px; }}
  h2 {{ font-size: 1.05em; font-weight: 600; margin: 28px 0 10px;
        border-bottom: 2px solid #e5e7eb; padding-bottom: 6px; color: #374151; }}
  .cards {{ display: flex; flex-wrap: wrap; gap: 12px; margin: 16px 0; }}
  .section {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 8px;
              padding: 18px 20px; margin-bottom: 18px; overflow-x: auto; }}
  .meta {{ font-size: 0.82em; color: #6b7280; margin-bottom: 20px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th {{ text-align: left; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>&#128269; Code Scanner Report</h1>
  <div class="meta">
    Directory: <strong>{result.directory}</strong> &nbsp;·&nbsp;
    Scanned: <strong>{scan_time}</strong>
  </div>

  <div class="cards">
    {_card("Files", str(result.total_files),
           f"{len(result.files_by_language)} language{'s' if len(result.files_by_language)!=1 else ''}")}
    {_card("Total Lines", f"{result.total_lines:,}",
           f"{result.code_lines:,} code")}
    {_card("Comments", f"{comment_pct}%",
           f"{result.comment_lines:,} lines")}
    {_card("Functions", str(result.total_functions),
           f"{result.total_classes} classes")}
    {_card("Smells", str(result.total_smells), "code issues")}
    {_card("Security", str(result.total_security_issues), "findings")}
    <div style='background:#fff;border:1px solid #e5e7eb;border-radius:8px;
                padding:18px 22px;min-width:130px;flex:1'>
      <div style='font-size:0.78em;color:#6b7280;text-transform:uppercase;
                  letter-spacing:.06em;margin-bottom:4px'>Quality</div>
      <div style='font-size:1.8em;font-weight:700;color:{grade_color}'>{grade}</div>
      <div style='font-size:0.8em;color:#6b7280;margin-top:2px'>{score_display}</div>
    </div>
  </div>

  <h2>Languages</h2>
  <div class="section">
    {_lang_bar_chart(result.files_by_language)}
  </div>

  <h2>Top Risk Files</h2>
  <div class="section">
    {_risk_table(result)}
  </div>

  <h2>Top Issues</h2>
  <div class="section">
    {_top_issues(result)}
  </div>

  <h2>Files</h2>
  <div class="section">
    {_file_table(result)}
  </div>
</div>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(html)
