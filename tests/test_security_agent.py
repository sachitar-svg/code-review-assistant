from pathlib import Path

import pytest

from agents import security_agent
from tools.bandit_runner import bandit_available, parse_bandit_json

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
BROKEN = (SAMPLES / "golden_sample_broken.py").read_text()
GOOD = (SAMPLES / "golden_sample.py").read_text()

BANDIT_JSON = """{"errors": [], "results": [
 {"code": "12 return eval(expr)", "issue_confidence": "HIGH",
  "issue_severity": "MEDIUM", "issue_text": "Use of possibly insecure function - consider using safer ast.literal_eval.",
  "line_number": 12, "test_id": "B307", "test_name": "blacklist"}
]}"""


def test_parse_bandit_json():
    findings, err = parse_bandit_json(BANDIT_JSON)
    assert err is None and len(findings) == 1
    f = findings[0]
    assert f["category"] == "security"
    assert f["source"] == "bandit"
    assert f["line"] == 12
    assert f["severity"] == "medium"
    assert "eval" in f["suggestion"]


def test_parse_bandit_with_log_prefix():
    findings, err = parse_bandit_json("[main] INFO profile\n" + BANDIT_JSON)
    assert err is None and len(findings) == 1


def test_parse_bandit_empty():
    findings, err = parse_bandit_json("", "")
    assert findings == [] and err


def test_security_skipped_on_syntax_error():
    result = security_agent.run({"code": BROKEN, "use_llm": False})
    assert result["status"] == "skipped"


@pytest.mark.skipif(not bandit_available(), reason="bandit not installed")
def test_security_agent_flags_eval():
    result = security_agent.run({"code": GOOD, "use_llm": False})
    assert any(f["line"] == 12 and f["rule"] == "B307" for f in result["findings"])
    assert result["findings"][0]["id"] == "SEC-001"
