"""Ask the LLM for extra findings and convert them to the standard format.  [M2]

Uses Member 1's wrapper: core/llm_client.py must expose
    call_llm(prompt: str) -> str
If it is missing or the call fails, we return [] so tool-only analysis still works.
"""
from pathlib import Path

from tools.finding_utils import extract_json, make_finding

PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"
MAX_LLM_FINDINGS = 10


def _get_llm():
    try:
        from core.llm_client import call_llm  # owned by Member 1
        return call_llm
    except Exception:  # ImportError or config problems
        return None


def llm_findings(prompt_file, code, category, extra_context=""):
    """Return (findings, error_message_or_None)."""
    call_llm = _get_llm()
    if call_llm is None:
        return [], "LLM client not available"
    try:
        template = (PROMPT_DIR / prompt_file).read_text(encoding="utf-8")
        numbered = "\n".join(f"{i}: {ln}" for i, ln in enumerate(code.splitlines(), 1))
        prompt = (template.replace("{code}", numbered)
                          .replace("{context}", extra_context or "None"))
        data = extract_json(call_llm(prompt))
    except Exception as exc:  # network, quota, file errors
        return [], f"LLM call failed: {exc}"

    items = data.get("findings", []) if isinstance(data, dict) else data
    if not isinstance(items, list):
        return [], "LLM returned unusable output"

    findings = []
    for item in items[:MAX_LLM_FINDINGS]:
        if not isinstance(item, dict) or not item.get("message"):
            continue
        line = item.get("line")
        findings.append(make_finding(
            category=category,
            message=item["message"],
            severity=item.get("severity", "low"),
            line=line if isinstance(line, int) else None,
            suggestion=item.get("suggestion", ""),
            source="llm",
        ))
    return findings, None
