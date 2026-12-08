# Member 2 – Analysis code

## Setup
    pip install -r requirements-m2.txt

## Run on the golden sample (no API key needed)
    python run_member2_demo.py samples/golden_sample.py --no-llm
    python run_member2_demo.py samples/golden_sample_broken.py --no-llm

## Then regenerate the expected outputs with the real tools installed
    python run_member2_demo.py samples/golden_sample.py --no-llm --save

## Run tests
    pytest tests -v

## Interface for Member 1 (orchestrator)
    from agents import error_agent, quality_agent, security_agent
    result = error_agent.run(state)      # same for quality_agent / security_agent
    state[error_agent.STATE_KEY] = result
    if result["meta"]["syntax_error"]:   # skip quality + security
        ...
- Input: state["code"], optional state["use_llm"] (default True).
- Output: {"agent","status","findings","error","meta"}; status is completed | failed | skipped.
- LLM: agents import `call_llm(prompt: str) -> str` from core/llm_client.py (Member 1).
  If it is missing or fails, tool-only analysis still works and a warning goes in meta["warnings"].
