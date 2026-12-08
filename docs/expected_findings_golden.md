# Expected findings on the golden sample  [M2]

Confirmed by our tests (compile + AST, no external tools):

| Version | Agent | Line | Finding | Source |
|---|---|---|---|---|
| broken | Error | 8 | Syntax error: expected ':' | compile |
| valid | Error | 3 | Loop skips first element (possible off-by-one) | ast |
| valid | Error | 5 | Possible ZeroDivisionError (`t / len(l)`) | ast |
| valid | Error | 9 | Possible ZeroDivisionError (`a / b`) | ast |

Expected from Pylint and Bandit. **Confirm by running `python run_member2_demo.py samples/golden_sample.py --no-llm` and paste the real output here before presenting:**

| Agent | Line | Expected finding | Rule |
|---|---|---|---|
| Quality | 1 | Missing module docstring | C0114 |
| Quality | 1, 8 | Argument name `l`, `a`, `b` does not conform to naming style | C0103 |
| Quality | 1, 8, 11 | Missing function docstring | C0116 |
| Quality | 12 | Use of eval (also reported by Pylint) | W0123 |
| Security | 12 | Possibly insecure function, use `ast.literal_eval` | B307 |

LLM-only (only appears with an API key; wording will vary): calc/t/l are vague names (Quality), `calc([])` crashes on empty list (Error).
