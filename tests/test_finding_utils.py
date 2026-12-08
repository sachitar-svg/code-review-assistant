from tools.finding_utils import (dedupe_findings, extract_json, finalize_findings,
                                 make_finding, normalize_severity)
from tools import llm_findings as lf


def test_normalize_severity():
    assert normalize_severity("HIGH") == "high"
    assert normalize_severity("convention") == "low"
    assert normalize_severity("warning") == "medium"
    assert normalize_severity("weird") == "low"


def test_dedupe_prefers_tool_over_llm():
    a = make_finding("error", "Division by zero!", "high", 5, source="llm")
    b = make_finding("error", "Division by zero", "high", 5, source="ast")
    result = dedupe_findings([a, b])
    assert len(result) == 1 and result[0]["source"] == "ast"


def test_finalize_sorts_and_numbers():
    low = make_finding("quality", "x", "low", 1, source="pylint")
    high = make_finding("quality", "y", "high", 9, source="pylint")
    result = finalize_findings([low, high], "QUA")
    assert [f["id"] for f in result] == ["QUA-001", "QUA-002"]
    assert result[0]["severity"] == "high"


def test_extract_json_handles_fences():
    assert extract_json('```json\n{"findings": []}\n```') == {"findings": []}
    assert extract_json("no json here") is None


def test_llm_findings_converts_reply(monkeypatch):
    reply = '{"findings": [{"line": 3, "severity": "medium", "message": "Off by one", "suggestion": "Use range(len(l))"}, {"bad": 1}]}'
    monkeypatch.setattr(lf, "_get_llm", lambda: (lambda prompt: reply))
    findings, err = lf.llm_findings("error_prompt.txt", "a = 1\n", "error")
    assert err is None and len(findings) == 1
    assert findings[0]["source"] == "llm" and findings[0]["line"] == 3


def test_llm_findings_survives_failure(monkeypatch):
    def boom(prompt):
        raise RuntimeError("quota")
    monkeypatch.setattr(lf, "_get_llm", lambda: boom)
    findings, err = lf.llm_findings("error_prompt.txt", "a = 1\n", "error")
    assert findings == [] and "quota" in err
