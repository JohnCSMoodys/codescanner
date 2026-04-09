"""Tests for security scanning."""

import pytest
from codescanner.analysis.security import scan_security


def _kinds(src, lang="Python"):
    return [i.kind for i in scan_security(src, lang)]


# ── Hardcoded credentials ──────────────────────────────────────────────────

def test_hardcoded_password():
    src = 'password = "s3cr3t123"\n'
    assert "hardcoded_password" in _kinds(src)


def test_hardcoded_api_key():
    src = 'API_KEY = "abcdef1234567890"\n'
    assert "hardcoded_api_key" in _kinds(src)


def test_hardcoded_secret_key():
    src = 'secret_key = "my-very-secret-value"\n'
    assert "hardcoded_secret" in _kinds(src)


def test_aws_key_pattern():
    src = "key = 'AKIAIOSFODNN7EXAMPLE'\n"
    assert "aws_access_key_id" in _kinds(src)


def test_github_token():
    src = "token = 'ghp_" + "A" * 36 + "'\n"
    assert "github_personal_token" in _kinds(src)


# ── Python dangerous calls ─────────────────────────────────────────────────

def test_eval_detected():
    src = "result = eval(user_input)\n"
    assert "dangerous_eval" in _kinds(src)


def test_exec_detected():
    src = "exec(code_string)\n"
    assert "dangerous_exec" in _kinds(src)


def test_os_system_detected():
    src = "os.system('ls -la')\n"
    assert "os_system" in _kinds(src)


def test_subprocess_shell_true():
    src = "subprocess.call(['cmd'], shell=True)\n"
    assert "shell_injection" in _kinds(src)


def test_pickle_load_detected():
    src = "data = pickle.loads(raw_bytes)\n"
    assert "insecure_deserialization" in _kinds(src)


def test_weak_hash_md5():
    src = "h = hashlib.md5(data)\n"
    assert "weak_hash" in _kinds(src)


# ── JavaScript dangerous calls ─────────────────────────────────────────────

def test_js_eval_detected():
    src = "const result = eval(userCode);\n"
    assert "dangerous_eval" in _kinds(src, "JavaScript")


def test_js_innerhtml_detected():
    src = "element.innerHTML = userInput;\n"
    assert "xss_innerhtml" in _kinds(src, "JavaScript")


# ── No false positives ─────────────────────────────────────────────────────

def test_no_false_positive_password_env():
    # Reading from env — not hardcoded
    src = "password = os.environ.get('PASSWORD')\n"
    assert "hardcoded_password" not in _kinds(src)


def test_empty_source_no_issues():
    assert _kinds("", "Python") == []
