"""Run all three analysis agents on a file and print the results.  [M2]

Usage:
    python run_member2_demo.py samples/golden_sample.py
    python run_member2_demo.py samples/golden_sample_broken.py
    python run_member2_demo.py samples/golden_sample.py --no-llm
    python run_member2_demo.py samples/golden_sample.py --save   # writes samples/expected/*.json
"""
import json
import sys
from pathlib import Path

from agents import error_agent, quality_agent, security_agent


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    code = Path(args[0]).read_text(encoding="utf-8")
    state = {"code": code, "use_llm": "--no-llm" not in sys.argv}

    results = {}
    error_result = error_agent.run(state)
    results["error_findings"] = error_result
    # Same branching rule the orchestrator will use:
    if error_result["meta"].get("syntax_error"):
        print("Syntax error found -> quality and security analysis skipped.\n")
    else:
        results["quality_findings"] = quality_agent.run(state)
        results["security_findings"] = security_agent.run(state)

    for key, res in results.items():
        print(f"=== {key} ({res['agent']}, status={res['status']}) ===")
        for f in res["findings"]:
            print(f"  {f['id']} [{f['severity']:<6}] line {f['line']}: "
                  f"{f['message']}  <{f['source']}>")
        if res["error"]:
            print("  error:", res["error"])
        for w in res["meta"].get("warnings", []):
            print("  warning:", w)
        print()

    if "--save" in sys.argv:
        out = Path(__file__).parent / "samples" / "expected"
        out.mkdir(parents=True, exist_ok=True)
        for key, res in results.items():
            (out / f"{key}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        print("Saved to", out)


if __name__ == "__main__":
    main()
