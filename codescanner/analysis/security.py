"""Security scanning: hardcoded secrets and dangerous API calls."""

import re
from typing import List, NamedTuple

from ..models import SecurityIssue


class _Pattern(NamedTuple):
    regex: re.Pattern
    kind: str
    severity: str
    message: str


# ── Credential / secret patterns (language-agnostic) ──────────────────────
_SECRET_PATTERNS: List[_Pattern] = [
    _Pattern(
        re.compile(r'(?i)(password|passwd|pwd)\s*[=:]\s*["\'][^"\']{4,}["\']'),
        "hardcoded_password", "critical", "Hardcoded password",
    ),
    _Pattern(
        re.compile(r'(?i)(api[_\-]?key|apikey)\s*[=:]\s*["\'][^"\']{8,}["\']'),
        "hardcoded_api_key", "critical", "Hardcoded API key",
    ),
    _Pattern(
        re.compile(r'(?i)(secret[_\-]?key|client[_\-]?secret)\s*[=:]\s*["\'][^"\']{8,}["\']'),
        "hardcoded_secret", "critical", "Hardcoded secret key",
    ),
    _Pattern(
        re.compile(r'(?i)(access[_\-]?token|auth[_\-]?token|bearer[_\-]?token)\s*[=:]\s*["\'][^"\']{8,}["\']'),
        "hardcoded_token", "critical", "Hardcoded auth token",
    ),
    _Pattern(
        re.compile(r'(?i)aws[_\-]?(access[_\-]?key[_\-]?id|secret[_\-]?access[_\-]?key)\s*[=:]\s*["\'][^"\']{8,}["\']'),
        "aws_credential", "critical", "AWS credential in source",
    ),
    _Pattern(
        re.compile(r'AKIA[0-9A-Z]{16}'),
        "aws_access_key_id", "critical", "AWS Access Key ID pattern",
    ),
    _Pattern(
        re.compile(r'-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY'),
        "embedded_private_key", "critical", "Private key embedded in source",
    ),
    _Pattern(
        re.compile(r'ghp_[A-Za-z0-9]{36}'),
        "github_personal_token", "critical", "GitHub personal access token",
    ),
    _Pattern(
        re.compile(r'ghs_[A-Za-z0-9]{36}'),
        "github_app_token", "critical", "GitHub App token",
    ),
    _Pattern(
        re.compile(r'xox[baprs]-[0-9A-Za-z\-]{10,}'),
        "slack_token", "critical", "Slack token",
    ),
    _Pattern(
        re.compile(r'(?i)(db[_\-]?password|database[_\-]?pass|mysql[_\-]?pwd|postgres[_\-]?password)\s*[=:]\s*["\'][^"\']{4,}["\']'),
        "hardcoded_db_password", "critical", "Hardcoded database password",
    ),
    _Pattern(
        re.compile(r'(?i)smtp[_\-]?password\s*[=:]\s*["\'][^"\']{4,}["\']'),
        "hardcoded_smtp_password", "high", "Hardcoded SMTP password",
    ),
    _Pattern(
        re.compile(r'(?i)(private[_\-]?key)\s*[=:]\s*["\'][^"\']{16,}["\']'),
        "hardcoded_private_key_string", "high", "Hardcoded private key string",
    ),
]

# ── Dangerous call patterns per language ──────────────────────────────────
_LANG_PATTERNS: dict = {
    "Python": [
        _Pattern(re.compile(r'\beval\s*\('), "dangerous_eval", "high", "eval() executes arbitrary code"),
        _Pattern(re.compile(r'\bexec\s*\('), "dangerous_exec", "high", "exec() executes arbitrary code"),
        _Pattern(re.compile(r'\bpickle\.loads?\s*\('), "insecure_deserialization", "high", "pickle with untrusted data allows RCE"),
        _Pattern(re.compile(r'subprocess\.\w+\([^)]*shell\s*=\s*True'), "shell_injection", "critical", "subprocess with shell=True enables injection"),
        _Pattern(re.compile(r'\bos\.system\s*\('), "os_system", "high", "os.system() vulnerable to injection"),
        _Pattern(re.compile(r'\bos\.popen\s*\('), "os_popen", "high", "os.popen() vulnerable to injection"),
        _Pattern(re.compile(r'\byaml\.load\s*\([^)]*\)(?!\s*#.*safe)'), "unsafe_yaml_load", "medium", "yaml.load() without SafeLoader can execute code"),
        _Pattern(re.compile(r'\bhashlib\.(md5|sha1)\s*\('), "weak_hash", "medium", "MD5/SHA-1 are cryptographically broken"),
        _Pattern(re.compile(r'\brandom\.(random|randint|choice|uniform)\s*\('), "weak_prng", "low", "random module is not cryptographically secure"),
        _Pattern(re.compile(r'(?i)(?:execute|cursor\.execute)\s*\(\s*["\']?\s*SELECT.*%[s|d]'), "sql_injection", "critical", "Possible SQL injection via %-formatting"),
        _Pattern(re.compile(r'(?i)(?:execute|cursor\.execute)\s*\(\s*f["\'].*SELECT'), "sql_injection_fstring", "critical", "Possible SQL injection via f-string"),
        _Pattern(re.compile(r'\b__import__\s*\('), "dynamic_import", "medium", "__import__() can load arbitrary modules"),
    ],
    "JavaScript": [
        _Pattern(re.compile(r'\beval\s*\('), "dangerous_eval", "high", "eval() executes arbitrary code"),
        _Pattern(re.compile(r'new\s+Function\s*\('), "function_constructor", "high", "Function() constructor is equivalent to eval"),
        _Pattern(re.compile(r'\.innerHTML\s*=\s*(?![\"\']<)'), "xss_innerhtml", "high", "innerHTML assignment risks XSS"),
        _Pattern(re.compile(r'document\.write\s*\('), "xss_document_write", "high", "document.write() risks XSS"),
        _Pattern(re.compile(r'child_process\.(?:exec|execSync|spawn)\s*\([^,)]*[\+`]'), "command_injection", "critical", "Dynamic command construction risks injection"),
    ],
    "TypeScript": [
        _Pattern(re.compile(r'\beval\s*\('), "dangerous_eval", "high", "eval() executes arbitrary code"),
        _Pattern(re.compile(r'new\s+Function\s*\('), "function_constructor", "high", "Function() constructor is equivalent to eval"),
        _Pattern(re.compile(r'\.innerHTML\s*=\s*(?![\"\']<)'), "xss_innerhtml", "high", "innerHTML assignment risks XSS"),
        _Pattern(re.compile(r'child_process\.(?:exec|execSync|spawn)\s*\([^,)]*[\+`]'), "command_injection", "critical", "Dynamic command construction risks injection"),
    ],
    "PHP": [
        _Pattern(re.compile(r'\beval\s*\('), "dangerous_eval", "high", "eval() executes arbitrary code"),
        _Pattern(re.compile(r'\bshell_exec\s*\('), "shell_exec", "critical", "shell_exec() vulnerable to injection"),
        _Pattern(re.compile(r'\b(?:system|passthru|popen)\s*\('), "os_command", "critical", "OS command execution function"),
        _Pattern(re.compile(r'\$_(GET|POST|REQUEST|COOKIE|SERVER)\['), "unvalidated_input", "medium", "Unvalidated user input used directly"),
        _Pattern(re.compile(r'mysql_query\s*\('), "deprecated_mysql", "medium", "mysql_query() is deprecated and unsafe"),
    ],
    "Ruby": [
        _Pattern(re.compile(r'\beval\s*\('), "dangerous_eval", "high", "eval() executes arbitrary code"),
        _Pattern(re.compile(r'`[^`]{1,200}`'), "backtick_execution", "high", "Backtick execution vulnerable to injection"),
        _Pattern(re.compile(r'\b(?:system|exec|spawn)\s*\('), "os_command", "high", "OS command execution"),
        _Pattern(re.compile(r'send\s*\(\s*params'), "unsafe_send", "high", "Dynamic method dispatch with user input"),
    ],
    "Java": [
        _Pattern(re.compile(r'Runtime\.getRuntime\(\)\.exec\('), "command_execution", "critical", "Direct runtime command execution"),
        _Pattern(re.compile(r'new\s+ProcessBuilder\s*\('), "process_builder", "high", "ProcessBuilder can execute commands"),
        _Pattern(re.compile(r'Statement\s+\w+\s*=.*createStatement\(\)'), "raw_sql_statement", "medium", "Use PreparedStatement to prevent SQL injection"),
        _Pattern(re.compile(r'(?:MD5|SHA-?1|DES)\b'), "weak_crypto", "medium", "Weak cryptographic algorithm"),
    ],
    "Go": [
        _Pattern(re.compile(r'exec\.Command\s*\([^)]*\+'), "command_injection", "high", "Dynamic command construction risks injection"),
        _Pattern(re.compile(r'fmt\.Sprintf\s*\([^)]*(?:SELECT|INSERT|UPDATE|DELETE)'), "sql_injection", "critical", "Possible SQL injection via Sprintf"),
        _Pattern(re.compile(r'html/template'), "safe_template", "low", "Using html/template is correct for HTML output"),
    ],
    "C": [
        _Pattern(re.compile(r'\bgets\s*\('), "unsafe_gets", "critical", "gets() has no bounds checking — use fgets()"),
        _Pattern(re.compile(r'\bstrcpy\s*\('), "unsafe_strcpy", "high", "strcpy() can overflow — use strncpy() or strlcpy()"),
        _Pattern(re.compile(r'\bsprintf\s*\('), "unsafe_sprintf", "medium", "sprintf() can overflow — use snprintf()"),
        _Pattern(re.compile(r'\bsystem\s*\('), "os_system", "high", "system() vulnerable to injection"),
    ],
    "C++": [
        _Pattern(re.compile(r'\bgets\s*\('), "unsafe_gets", "critical", "gets() has no bounds checking"),
        _Pattern(re.compile(r'\bstrcpy\s*\('), "unsafe_strcpy", "high", "strcpy() can overflow"),
        _Pattern(re.compile(r'\bsystem\s*\('), "os_system", "high", "system() vulnerable to injection"),
    ],
    "Shell": [
        _Pattern(re.compile(r'eval\s+'), "dangerous_eval", "high", "eval in shell can execute arbitrary code"),
        _Pattern(re.compile(r'curl\s+.*\|\s*(?:ba)?sh'), "curl_pipe_sh", "critical", "Piping curl output to shell is dangerous"),
    ],
}

# ── Generic patterns for all languages ────────────────────────────────────
_GENERIC_PATTERNS: List[_Pattern] = [
    _Pattern(
        re.compile(r'\b(?:25[0-5]|2[0-4]\d|[01]?\d\d?)(?:\.\b(?:25[0-5]|2[0-4]\d|[01]?\d\d?)){3}\b'),
        "hardcoded_ip", "low", "Hardcoded IP address",
    ),
    _Pattern(
        re.compile(r'(?i)TODO.*(?:security|vuln|inject|auth|bypass|cve)', re.IGNORECASE),
        "security_todo", "medium", "Security-related TODO comment",
    ),
]


def scan_security(content: str, language: str) -> List[SecurityIssue]:
    issues: List[SecurityIssue] = []
    lines = content.splitlines()

    # Secret detection (line-by-line, first match wins per line)
    for i, line in enumerate(lines, 1):
        for pat in _SECRET_PATTERNS:
            if pat.regex.search(line):
                issues.append(
                    SecurityIssue(
                        kind=pat.kind,
                        severity=pat.severity,
                        message=f"{pat.message}: {line.strip()[:100]}",
                        line=i,
                    )
                )
                break  # one secret issue per line

    # Language-specific dangerous calls
    for pat in _LANG_PATTERNS.get(language, []):
        for i, line in enumerate(lines, 1):
            if pat.regex.search(line):
                issues.append(
                    SecurityIssue(
                        kind=pat.kind,
                        severity=pat.severity,
                        message=f"{pat.message}: {line.strip()[:100]}",
                        line=i,
                    )
                )

    # Generic patterns
    for pat in _GENERIC_PATTERNS:
        for i, line in enumerate(lines, 1):
            if pat.regex.search(line):
                issues.append(
                    SecurityIssue(
                        kind=pat.kind,
                        severity=pat.severity,
                        message=f"{pat.message}: {line.strip()[:80]}",
                        line=i,
                    )
                )

    return issues
