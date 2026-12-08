from pathlib import Path

from agents import error_agent
from tools.ast_checker import check_syntax, find_runtime_risks

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
BROKEN = (SAMPLES / "golden_sample_broken.py").read_text()
GOOD = (SAMPLES / "golden_sample.py").read_text()


def test_syntax_error_detected_on_line_8():
    findings = check_syntax(BROKEN)
    assert len(findings) == 1
    assert findings[0]["line"] == 8
    assert findings[0]["source"] == "compile"
    assert findings[0]["severity"] == "high"


def test_valid_code_has_no_syntax_findings():
    assert check_syntax(GOOD) == []


def test_runtime_risks_on_golden_sample():
    rules = {(f["rule"], f["line"]) for f in find_runtime_risks(GOOD)}
    assert ("range-skips-first", 3) in rules      # off-by-one candidate
    assert ("div-by-zero-risk", 5) in rules       # t / len(l)
    assert ("div-by-zero-risk", 9) in rules       # a / b


def test_literal_zero_division_is_high():
    f = find_runtime_risks("x = 1 / 0\n")
    assert f[0]["severity"] == "high"


def test_bare_except_and_mutable_default():
    code = "def f(a=[]):\n    try:\n        pass\n    except:\n        pass\n"
    rules = {f["rule"] for f in find_runtime_risks(code)}
    assert {"mutable-default", "bare-except"} <= rules


def test_agent_stops_early_on_syntax_error():
    result = error_agent.run({"code": BROKEN, "use_llm": False})
    assert result["status"] == "completed"
    assert result["meta"]["syntax_error"] is True
    assert len(result["findings"]) == 1
    assert result["findings"][0]["id"] == "ERR-001"


def test_agent_on_valid_code_without_llm():
    result = error_agent.run({"code": GOOD, "use_llm": False})
    assert result["meta"]["syntax_error"] is False
    assert result["findings"]
    assert all(f["category"] == "error" for f in result["findings"])
    assert [f["id"] for f in result["findings"]][0] == "ERR-001"


def test_agent_survives_empty_code():
    result = error_agent.run({"code": "", "use_llm": False})
    assert result["status"] in ("completed", "failed")
