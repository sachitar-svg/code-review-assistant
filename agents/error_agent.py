"""Code Error Detection Agent.  [M2]

Tools: compile()/ast (syntax + structural risks), Pylint errors-only, LLM (logic bugs).
Input : state["code"]  (optional state["use_llm"], default True)
Output: standard agent result; goes to state["error_findings"].
        result["meta"]["syntax_error"] is True when code cannot be parsed, so the
        orchestrator can skip the other agents.
"""
from tools.ast_checker import check_syntax, find_runtime_risks
from tools.finding_utils import finalize_findings, make_result
from tools.llm_findings import llm_findings
from tools.pylint_runner import run_pylint

AGENT_NAME = "error_detection"
STATE_KEY = "error_findings"


def _summarize(findings):
    return "\n".join(f"- line {f['line']}: {f['message']}" for f in findings) or "None"


def run(state):
    code = state.get("code", "")
    use_llm = state.get("use_llm", True)
    meta = {"tools_used": [], "warnings": [], "syntax_error": False}

    try:
        syntax = check_syntax(code)
        meta["tools_used"].append("compile")
        if syntax:
            # Nothing else can analyse unparsable code; stop early and report.
            meta["syntax_error"] = True
            return make_result(AGENT_NAME, finalize_findings(syntax, "ERR"), meta=meta)

        findings = find_runtime_risks(code)
        meta["tools_used"].append("ast")

        pylint_findings, err = run_pylint(code, mode="errors")
        if err:
            meta["warnings"].append(err)
        else:
            meta["tools_used"].append("pylint")
            findings += pylint_findings

        if use_llm:
            extra, err = llm_findings("error_prompt.txt", code, "error",
                                      _summarize(findings))
            if err:
                meta["warnings"].append(err)
            else:
                meta["tools_used"].append("llm")
                findings += extra

        return make_result(AGENT_NAME, finalize_findings(findings, "ERR"), meta=meta)
    except Exception as exc:  # never crash the whole workflow
        return make_result(AGENT_NAME, status="failed", error=str(exc), meta=meta)
