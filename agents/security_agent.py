"""Security Analysis Agent.  [M2]

Tools: Bandit, LLM (extra risks and plain-language explanation).
Input : state["code"]  (optional state["use_llm"], default True)
Output: standard agent result; goes to state["security_findings"].
"""
from tools.ast_checker import check_syntax
from tools.bandit_runner import run_bandit
from tools.finding_utils import finalize_findings, make_result
from tools.llm_findings import llm_findings

AGENT_NAME = "security_analysis"
STATE_KEY = "security_findings"


def _summarize(findings):
    return "\n".join(f"- line {f['line']}: {f['message']}" for f in findings) or "None"


def run(state):
    code = state.get("code", "")
    use_llm = state.get("use_llm", True)
    meta = {"tools_used": [], "warnings": []}

    try:
        if check_syntax(code):
            return make_result(AGENT_NAME, status="skipped",
                               error="Skipped: code has syntax errors.", meta=meta)

        findings, bandit_err = run_bandit(code)
        if bandit_err:
            meta["warnings"].append(bandit_err)
        else:
            meta["tools_used"].append("bandit")

        if use_llm:
            extra, err = llm_findings("security_prompt.txt", code, "security",
                                      _summarize(findings))
            if err:
                meta["warnings"].append(err)
            else:
                meta["tools_used"].append("llm")
                findings += extra

        if not meta["tools_used"]:
            return make_result(AGENT_NAME, status="failed",
                               error="; ".join(meta["warnings"]) or "No tool ran",
                               meta=meta)
        return make_result(AGENT_NAME, finalize_findings(findings, "SEC"), meta=meta)
    except Exception as exc:
        return make_result(AGENT_NAME, status="failed", error=str(exc), meta=meta)
