"""Shared helpers for building findings in the team's standard format.  [M2]

Standard finding:
  {"id", "category", "severity", "line", "message", "suggestion", "source"}
Standard agent result:
  {"agent", "status", "findings", "error", "meta"}
"""
import json
import re

SEVERITIES = ("low", "medium", "high")
CATEGORIES = ("error", "quality", "security")
SOURCES = ("ast", "pylint", "bandit", "llm", "compile")
_SEV_ORDER = {"high": 0, "medium": 1, "low": 2}


def normalize_severity(value, default="low"):
    """Map any tool's severity wording to low / medium / high."""
    v = str(value or "").strip().lower()
    mapping = {
        "critical": "high", "error": "high", "fatal": "high", "high": "high",
        "warning": "medium", "medium": "medium",
        "convention": "low", "refactor": "low", "info": "low",
        "informational": "low", "low": "low",
    }
    return mapping.get(v, default)


def make_finding(category, message, severity="low", line=None,
                 suggestion="", source="llm", rule=None):
    """Build one finding (id is assigned later by finalize_findings)."""
    finding = {
        "id": "",
        "category": category,
        "severity": normalize_severity(severity),
        "line": line if isinstance(line, int) and line > 0 else None,
        "message": str(message).strip(),
        "suggestion": str(suggestion or "").strip(),
        "source": source,
    }
    if rule:
        finding["rule"] = rule
    return finding


def make_result(agent, findings=None, status="completed", error=None, meta=None):
    """Build the standard agent output."""
    return {
        "agent": agent,
        "status": status,  # completed | failed | skipped
        "findings": findings or [],
        "error": error,
        "meta": meta or {},
    }


def dedupe_findings(findings):
    """Drop findings that report the same thing on the same line.

    Tool findings win over LLM findings (tools are deterministic).
    """
    priority = {"compile": 0, "ast": 1, "bandit": 1, "pylint": 1, "llm": 2}
    ordered = sorted(findings, key=lambda f: priority.get(f["source"], 3))
    seen, unique = set(), []
    for f in ordered:
        key = (f["line"], _norm_text(f["message"]))
        if key in seen:
            continue
        seen.add(key)
        unique.append(f)
    return unique


def _norm_text(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def finalize_findings(findings, prefix):
    """Dedupe, sort (severity, then line) and assign ids like SEC-001."""
    findings = dedupe_findings(findings)
    findings.sort(key=lambda f: (_SEV_ORDER[f["severity"]], f["line"] or 10**9))
    for i, f in enumerate(findings, start=1):
        f["id"] = f"{prefix}-{i:03d}"
    return findings


def extract_json(text):
    """Pull the first JSON object/array out of an LLM reply (handles ``` fences)."""
    if not text:
        return None
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    for opener, closer in (("{", "}"), ("[", "]")):
        start, end = cleaned.find(opener), cleaned.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start:end + 1])
            except json.JSONDecodeError:
                continue
    return None
