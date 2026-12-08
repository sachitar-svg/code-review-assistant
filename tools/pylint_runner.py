"""Run Pylint on submitted code and convert the output to standard findings.  [M2]

Two modes:
  "quality" -> convention / refactor / warning messages (Code Quality Agent)
  "errors"  -> only real error messages like undefined names (Error Detection Agent)

Requires:  pip install pylint
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.finding_utils import make_finding

TIMEOUT_SECONDS = 30

# Messages that are noise for student snippets run from a temp file.
_ALWAYS_DISABLED = "import-error,no-name-in-module,fixme"

SUGGESTIONS = {
    "invalid-name": "Rename it to a clear, descriptive snake_case name "
                    "(for example `numbers` instead of `l`).",
    "missing-module-docstring": "Add a short docstring at the top describing the file.",
    "missing-function-docstring": "Add a docstring explaining what the function does, "
                                  "its parameters and return value.",
    "missing-class-docstring": "Add a docstring describing the class.",
    "unused-variable": "Remove the variable or use it.",
    "unused-import": "Remove the unused import.",
    "unused-argument": "Remove the argument or use it in the function.",
    "line-too-long": "Break the line into shorter lines (limit is 100 characters).",
    "trailing-whitespace": "Delete the spaces at the end of the line.",
    "missing-final-newline": "End the file with a newline.",
    "redefined-outer-name": "Use a different name so it does not shadow a global.",
    "too-many-locals": "Split the function into smaller functions.",
    "too-many-branches": "Simplify the logic or split the function.",
    "broad-exception-caught": "Catch a specific exception type instead of Exception.",
    "consider-using-enumerate": "Use enumerate() instead of range(len(...)).",
    "undefined-variable": "Define the variable before using it, or fix the spelling.",
    "used-before-assignment": "Assign the variable before this line.",
    "unreachable": "Remove the code that can never run.",
    "eval-used": "Avoid eval(); use ast.literal_eval or a safe parser.",
}

_TYPE_SEVERITY = {
    "fatal": "high", "error": "high",
    "warning": "medium",
    "convention": "low", "refactor": "low", "info": "low",
}


def pylint_available():
    try:
        proc = subprocess.run([sys.executable, "-m", "pylint", "--version"],
                              capture_output=True, text=True, timeout=15)
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def run_pylint(code, mode="quality"):
    """Return (findings, error_message_or_None)."""
    if mode not in ("quality", "errors"):
        raise ValueError("mode must be 'quality' or 'errors'")

    if mode == "quality":
        select = ["--disable=" + _ALWAYS_DISABLED + ",E,F"]
    else:
        select = ["--disable=all", "--enable=E",
                  "--disable=" + _ALWAYS_DISABLED]

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "submitted.py"
        path.write_text(code, encoding="utf-8")
        cmd = [sys.executable, "-m", "pylint", str(path),
               "--output-format=json", "--score=n", "--persistent=n",
               "--max-line-length=100", *select]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True,
                                  timeout=TIMEOUT_SECONDS, cwd=tmp)
        except subprocess.TimeoutExpired:
            return [], f"Pylint timed out after {TIMEOUT_SECONDS}s"
        except OSError as exc:
            return [], f"Could not start Pylint: {exc}"

    if "No module named pylint" in proc.stderr:
        return [], "Pylint is not installed (pip install pylint)"
    return parse_pylint_json(proc.stdout, mode, proc.stderr)


def parse_pylint_json(raw, mode="quality", stderr=""):
    """Convert Pylint's JSON output into findings. Separate for easy testing."""
    raw = (raw or "").strip()
    if not raw:
        # Pylint prints nothing on stdout when there are no messages with some versions.
        return ([], None) if not stderr.strip() else ([], stderr.strip()[:300])
    try:
        messages = json.loads(raw)
    except json.JSONDecodeError:
        return [], "Could not parse Pylint output"

    category = "quality" if mode == "quality" else "error"
    findings = []
    for msg in messages:
        symbol = msg.get("symbol", "")
        findings.append(make_finding(
            category=category,
            message=f"{msg.get('message', '').strip()} [{msg.get('message-id', '')}]",
            severity=_TYPE_SEVERITY.get(msg.get("type", ""), "low"),
            line=msg.get("line"),
            suggestion=SUGGESTIONS.get(symbol, "See the Pylint documentation for "
                                               f"'{symbol}'."),
            source="pylint",
            rule=symbol,
        ))
    return findings, None
