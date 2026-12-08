"""Run Bandit on submitted code and convert the output to standard findings.  [M2]

Requires:  pip install bandit
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.finding_utils import make_finding

TIMEOUT_SECONDS = 30

# Short, student-friendly fixes for the most common Bandit test ids.
SUGGESTIONS = {
    "B101": "Do not rely on assert for validation; use if/raise instead.",
    "B102": "Avoid exec(); redesign so code is not built from strings.",
    "B104": "Bind to 127.0.0.1 instead of all interfaces unless you really need it.",
    "B105": "Do not hardcode passwords; read them from environment variables (.env).",
    "B106": "Do not hardcode passwords; read them from environment variables (.env).",
    "B107": "Do not hardcode passwords; read them from environment variables (.env).",
    "B110": "Do not silently ignore errors; handle or log the exception.",
    "B113": "Always pass a timeout= to requests calls.",
    "B201": "Never run Flask with debug=True in production.",
    "B301": "Avoid pickle on untrusted data; use JSON instead.",
    "B303": "Use SHA-256 or stronger instead of MD5/SHA1.",
    "B307": "Never eval() user input. Use ast.literal_eval for literals or a safe "
            "expression parser.",
    "B311": "Use the `secrets` module for security-sensitive randomness.",
    "B324": "Use SHA-256 or stronger instead of MD5/SHA1.",
    "B506": "Use yaml.safe_load() instead of yaml.load().",
    "B602": "Do not use shell=True; pass the command as a list of arguments.",
    "B605": "Avoid os.system(); use subprocess.run([...]) without a shell.",
    "B607": "Use the full path to the executable instead of a partial path.",
    "B608": "Use parameterized SQL queries instead of building SQL with strings.",
}


def bandit_available():
    try:
        proc = subprocess.run([sys.executable, "-m", "bandit", "--version"],
                              capture_output=True, text=True, timeout=15)
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def run_bandit(code):
    """Return (findings, error_message_or_None)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "submitted.py"
        path.write_text(code, encoding="utf-8")
        cmd = [sys.executable, "-m", "bandit", "-f", "json", "-q", str(path)]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True,
                                  timeout=TIMEOUT_SECONDS, cwd=tmp)
        except subprocess.TimeoutExpired:
            return [], f"Bandit timed out after {TIMEOUT_SECONDS}s"
        except OSError as exc:
            return [], f"Could not start Bandit: {exc}"

    if "No module named bandit" in proc.stderr:
        return [], "Bandit is not installed (pip install bandit)"
    return parse_bandit_json(proc.stdout, proc.stderr)


def parse_bandit_json(raw, stderr=""):
    """Convert Bandit's JSON output into findings. Separate for easy testing."""
    raw = (raw or "").strip()
    if not raw:
        return [], (stderr.strip()[:300] or "Bandit produced no output")
    try:
        # Bandit may print log lines before the JSON object.
        data = json.loads(raw[raw.find("{"):])
    except (json.JSONDecodeError, ValueError):
        return [], "Could not parse Bandit output"

    findings = []
    for item in data.get("results", []):
        test_id = item.get("test_id", "")
        confidence = str(item.get("issue_confidence", "")).title()
        findings.append(make_finding(
            category="security",
            message=f"{item.get('issue_text', '').strip()} "
                    f"[{test_id}, confidence: {confidence}]",
            severity=item.get("issue_severity", "low"),
            line=item.get("line_number"),
            suggestion=SUGGESTIONS.get(test_id, "Review this pattern and use a safer "
                                                "alternative."),
            source="bandit",
            rule=test_id,
        ))
    return findings, None
