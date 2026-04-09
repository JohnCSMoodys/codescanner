"""CLI entry point for codescanner."""

import argparse
import os
import sys

from . import __version__
from .analysis.complexity import compute_complexity
from .analysis.quality import score_file, score_overall
from .analysis.risk import compute_risk_score, risk_label
from .analysis.security import scan_security
from .analysis.smells import detect_smells
from .git_churn import get_file_churn
from .languages import detect_language
from .metrics import count_lines, extract_functions_classes
from .models import FileResult, ScanResult
from .reporter import write_html, write_json
from .traversal import iter_files


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="codescanner",
        description="Static analysis CLI — metrics, smells, security, quality score.",
    )
    parser.add_argument("directory", help="Path to the codebase to scan")
    parser.add_argument(
        "--output", "-o",
        metavar="FILE",
        help="Write JSON results to FILE (default: stdout)",
    )
    parser.add_argument(
        "--report", "-r",
        metavar="FILE",
        help="Write HTML report to FILE",
    )
    parser.add_argument(
        "--ignore",
        metavar="DIR",
        action="append",
        default=[],
        help="Additional directory names to ignore (repeatable)",
    )
    parser.add_argument(
        "--complexity-threshold",
        type=int,
        default=10,
        metavar="N",
        help="Cyclomatic complexity threshold for smell flagging (default: 10)",
    )
    parser.add_argument(
        "--no-security",
        action="store_true",
        help="Skip security scanning",
    )
    parser.add_argument(
        "--no-smells",
        action="store_true",
        help="Skip code smell detection",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print progress to stderr",
    )
    parser.add_argument(
        "--risk",
        action="store_true",
        help="Compute tech-debt risk scores using git churn + complexity + smells",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"codescanner {__version__}",
    )
    return parser.parse_args(argv)


def _log(msg: str, verbose: bool) -> None:
    if verbose:
        print(msg, file=sys.stderr)


def scan_directory(
    directory: str,
    extra_ignore=None,
    complexity_threshold: int = 10,
    run_security: bool = True,
    run_smells: bool = True,
    run_risk: bool = False,
    verbose: bool = False,
) -> ScanResult:
    directory = os.path.abspath(directory)
    file_results = []
    files_by_language: dict = {}

    # Patch smell threshold at module level to honour CLI flag
    import codescanner.analysis.smells as _smells_mod
    _smells_mod.MAX_COMPLEXITY = complexity_threshold

    # Git churn data (keyed by relative path)
    churn_map: dict = {}
    if run_risk:
        _log("Computing git churn…", verbose)
        churn_map = get_file_churn(directory)

    all_paths = list(iter_files(directory, extra_ignore or []))
    _log(f"Found {len(all_paths)} files to analyse…", verbose)

    for path in all_paths:
        language = detect_language(path)
        if language is None:
            continue

        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                content = fh.read()
        except OSError:
            continue

        # Basic metrics
        code, comments, blanks = count_lines(content, language)
        total = code + comments + blanks

        # Functions / classes
        functions, classes, parse_err = extract_functions_classes(content, language)

        # Complexity
        compute_complexity(content, language, functions)

        # Smells
        smells = (
            detect_smells(content, language, functions, classes)
            if run_smells
            else []
        )

        # Security
        security = scan_security(content, language) if run_security else []

        fr = FileResult(
            path=path,
            language=language,
            total_lines=total,
            code_lines=code,
            comment_lines=comments,
            blank_lines=blanks,
            functions=functions,
            classes=classes,
            smells=smells,
            security_issues=security,
            parse_error=parse_err,
        )

        # Quality score
        fr.quality_score, fr.quality_grade = score_file(fr)

        # Risk score (requires --risk)
        if run_risk:
            rel = os.path.relpath(path, directory)
            fr.churn = churn_map.get(rel, 0)
            fr.risk_score = compute_risk_score(fr, fr.churn)
            fr.risk_label = risk_label(fr.risk_score)

        file_results.append(fr)
        files_by_language[language] = files_by_language.get(language, 0) + 1
        _log(f"  {os.path.relpath(path, directory)}  [{language}]", verbose)

    # Aggregate
    overall_score, overall_grade = score_overall(file_results)

    return ScanResult(
        directory=directory,
        total_files=len(file_results),
        files_by_language=files_by_language,
        total_lines=sum(f.total_lines for f in file_results),
        code_lines=sum(f.code_lines for f in file_results),
        comment_lines=sum(f.comment_lines for f in file_results),
        blank_lines=sum(f.blank_lines for f in file_results),
        total_functions=sum(len(f.functions) for f in file_results),
        total_classes=sum(len(f.classes) for f in file_results),
        total_smells=sum(len(f.smells) for f in file_results),
        total_security_issues=sum(len(f.security_issues) for f in file_results),
        overall_quality_score=overall_score,
        overall_quality_grade=overall_grade,
        files=file_results,
    )


def main(argv=None):
    args = _parse_args(argv)

    if not os.path.isdir(args.directory):
        print(f"error: '{args.directory}' is not a directory", file=sys.stderr)
        sys.exit(1)

    result = scan_directory(
        directory=args.directory,
        extra_ignore=args.ignore,
        complexity_threshold=args.complexity_threshold,
        run_security=not args.no_security,
        run_smells=not args.no_smells,
        run_risk=args.risk,
        verbose=args.verbose,
    )

    # JSON output
    json_str = write_json(result, args.output)
    if not args.output:
        print(json_str)
    else:
        print(f"JSON written to {args.output}", file=sys.stderr)

    # HTML report
    if args.report:
        write_html(result, args.report)
        print(f"HTML report written to {args.report}", file=sys.stderr)

    # Risk table
    if args.risk:
        risky = [f for f in result.files if f.risk_score is not None]
        risky.sort(key=lambda f: -(f.risk_score or 0))
        print("\n=== Top Risk Files ===", file=sys.stderr)
        print(f"{'Risk':>6}  {'Label':<8}  {'Churn':>5}  File", file=sys.stderr)
        print("-" * 60, file=sys.stderr)
        for fr in risky[:10]:
            rel = os.path.relpath(fr.path, result.directory)
            print(
                f"{fr.risk_score:>6.1f}  {fr.risk_label:<8}  {fr.churn:>5}  {rel}",
                file=sys.stderr,
            )

    # Print summary to stderr
    grade = result.overall_quality_grade or "?"
    score = result.overall_quality_score
    print(
        f"\nSummary: {result.total_files} files · "
        f"{result.total_lines:,} lines · "
        f"{result.total_functions} functions · "
        f"{result.total_smells} smells · "
        f"{result.total_security_issues} security issues · "
        f"Quality {grade} ({score})",
        file=sys.stderr,
    )
