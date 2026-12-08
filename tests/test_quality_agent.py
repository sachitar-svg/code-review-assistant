from pathlib import Path

import pytest

from agents import quality_agent
from tools.pylint_runner import parse_pylint_json, pylint_available

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
BROKEN = (SAMPLES / "golden_sample_broken.py").read_text()

PYLINT_JSON = """[
 {"type": "convention", "line": 1, "symbol": "invalid-name",
  "message": "Argument name \\"l\\" doesn't conform to snake_case naming style",
  "message-id": "C0103"},
 {"type": "convention", "line": 1, "symbol": "missing-function-docstring",
  "message": "Missing function or method docstring", "message-id": "C0116"},
 {"type": "warning", "line": 4, "symbol": "unused-variable",
  "message": "Unused variable 'x'", "message-id": "W0612"}
]"""


def test_parse_pylint_json():
    findings, err = parse_pylint_json(PYLINT_JSON, "quality")
    assert err is None and len(findings) == 3
    assert findings[0]["source"] == "pylint"
    assert findings[0]["category"] == "quality"
    assert findings[0]["severity"] == "low"
    assert findings[2]["severity"] == "medium"
    assert "descriptive" in findings[0]["suggestion"]


def test_parse_pylint_bad_output():
    findings, err = parse_pylint_json("not json", "quality")
    assert findings == [] and err


def test_parse_pylint_errors_mode_category():
    findings, _ = parse_pylint_json(
        '[{"type":"error","line":2,"symbol":"undefined-variable",'
        '"message":"Undefined variable \'z\'","message-id":"E0602"}]', "errors")
    assert findings[0]["category"] == "error"
    assert findings[0]["severity"] == "high"


def test_quality_skipped_on_syntax_error():
    result = quality_agent.run({"code": BROKEN, "use_llm": False})
    assert result["status"] == "skipped"


@pytest.mark.skipif(not pylint_available(), reason="pylint not installed")
def test_quality_agent_finds_naming_and_docstrings():
    code = "def calculate(BadName):\n    return BadName\n"
    result = quality_agent.run({"code": code, "use_llm": False})
    rules = {f.get("rule") for f in result["findings"]}
    assert "invalid-name" in rules
    assert "missing-function-docstring" in rules
