"""Data models for scan results."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class FunctionInfo:
    name: str
    line: int
    end_line: int
    params: int
    complexity: int = 1

    @property
    def lines(self) -> int:
        return max(1, self.end_line - self.line + 1)


@dataclass
class ClassInfo:
    name: str
    line: int
    end_line: int
    method_count: int

    @property
    def lines(self) -> int:
        return max(1, self.end_line - self.line + 1)


@dataclass
class SmellIssue:
    kind: str
    message: str
    line: int
    severity: str  # 'low' | 'medium' | 'high'


@dataclass
class SecurityIssue:
    kind: str
    message: str
    line: int
    severity: str  # 'low' | 'medium' | 'high' | 'critical'


@dataclass
class FileResult:
    path: str
    language: str
    total_lines: int
    code_lines: int
    comment_lines: int
    blank_lines: int
    functions: List[FunctionInfo] = field(default_factory=list)
    classes: List[ClassInfo] = field(default_factory=list)
    smells: List[SmellIssue] = field(default_factory=list)
    security_issues: List[SecurityIssue] = field(default_factory=list)
    quality_score: Optional[float] = None
    quality_grade: Optional[str] = None
    parse_error: Optional[str] = None
    churn: int = 0
    risk_score: Optional[float] = None
    risk_label: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "language": self.language,
            "metrics": {
                "total_lines": self.total_lines,
                "code_lines": self.code_lines,
                "comment_lines": self.comment_lines,
                "blank_lines": self.blank_lines,
            },
            "functions": [
                {
                    "name": f.name,
                    "line": f.line,
                    "lines": f.lines,
                    "params": f.params,
                    "complexity": f.complexity,
                }
                for f in self.functions
            ],
            "classes": [
                {
                    "name": c.name,
                    "line": c.line,
                    "lines": c.lines,
                    "methods": c.method_count,
                }
                for c in self.classes
            ],
            "smells": [
                {
                    "kind": s.kind,
                    "message": s.message,
                    "line": s.line,
                    "severity": s.severity,
                }
                for s in self.smells
            ],
            "security_issues": [
                {
                    "kind": i.kind,
                    "message": i.message,
                    "line": i.line,
                    "severity": i.severity,
                }
                for i in self.security_issues
            ],
            "quality_score": self.quality_score,
            "quality_grade": self.quality_grade,
            "parse_error": self.parse_error,
            "churn": self.churn,
            "risk_score": self.risk_score,
            "risk_label": self.risk_label,
        }


@dataclass
class ScanResult:
    directory: str
    total_files: int
    files_by_language: Dict[str, int]
    total_lines: int
    code_lines: int
    comment_lines: int
    blank_lines: int
    total_functions: int
    total_classes: int
    total_smells: int
    total_security_issues: int
    overall_quality_score: Optional[float]
    overall_quality_grade: Optional[str]
    files: List[FileResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "directory": self.directory,
            "summary": {
                "total_files": self.total_files,
                "files_by_language": self.files_by_language,
                "total_lines": self.total_lines,
                "code_lines": self.code_lines,
                "comment_lines": self.comment_lines,
                "blank_lines": self.blank_lines,
                "total_functions": self.total_functions,
                "total_classes": self.total_classes,
                "total_smells": self.total_smells,
                "total_security_issues": self.total_security_issues,
                "overall_quality_score": self.overall_quality_score,
                "overall_quality_grade": self.overall_quality_grade,
            },
            "files": [f.to_dict() for f in self.files],
        }
