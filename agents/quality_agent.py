"""Code Quality Agent.  [M2]

Tools: Pylint (conventions, refactor, warnings), LLM (are names meaningful?).
Input : state["code"]  (optional state["use_llm"], default True)
Output: standard agent result; goes to state["quality_findings"].
"""
from tools.ast_checker import check_syntax
from tools.finding_utils import finalize_findings, make_result
from tools.llm_findings import llm_findings
from tools.pylint_runner import run_pylint

AGENT_NAME = "code_quality"
STATE_KEY = "quality_findings"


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

        findings, pylint_err = run_pylint(code, mode="quality")
        if pylint_err:
            meta["warnings"].append(pylint_err)
        else:
            meta["tools_used"].append("pylint")

        if use_llm:
            extra, err = llm_findings("quality_prompt.txt", code, "quality",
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
        return make_result(AGENT_NAME, finalize_findings(findings, "QUA"), meta=meta)
    except Exception as exc:
        return make_result(AGENT_NAME, status="failed", error=str(exc), meta=meta)
