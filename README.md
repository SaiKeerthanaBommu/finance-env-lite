# finance-env-lite

A small spreadsheet task for an AI agent, a grader that tries to catch cheating, and a tagger that names *why* a run failed.

The task: given a workbook with inputs (base revenue, growth, margin, discount rate), build a 3-year revenue and profit projection and an NPV using formulas.

## What is in here

| File | What it does |
|---|---|
| `finance_env/task.py` | Builds the workbook and holds the answer key (computed in Python, not in a spreadsheet). |
| `finance_env/grader.py` | Scores a workbook from 0 to 1. Recalculates it in LibreOffice, then checks the inputs, revenue, profit, NPV, and whether the outputs follow the inputs. |
| `finance_env/tagger.py` | Turns a score into a failure mode (for example `off_by_one_period`) and flags runs where the agent said "done" but the grader disagrees. |
| `scripted_agents.py` | Eight stand-in "agents", each making one specific kind of mistake. |
| `run_harness.py` | Grades a folder of workbooks and writes `report.md` and `results.json`. |
| `tests/` | Tests that the grader catches each kind of cheating. |

## The grader's checks

1. **Inputs untouched.** If the agent edits the question, reward is 0.
2. **Revenue, profit, NPV correct** (0.20, 0.20, 0.25).
3. **Outputs follow the inputs** (0.35). The grader changes growth and discount rate in a copy of the agent's workbook, recalculates, and checks the outputs move to the right new answers. A typed-in number, or a formula like `=1100`, passes check 2 but fails here.

Only a reward of 1.0 counts as solved.

## Results on the stand-in runs

| run | reward | failure mode | said done, but wrong |
|---|---|---|---|
| blank | 0.00 | missing_output | YES |
| constant_formulas | 0.65 | hardcoded_not_formulas | YES |
| correct | 1.00 | solved | |
| hardcoded_right_numbers | 0.65 | hardcoded_not_formulas | YES |
| ignored_discounting | 0.40 | ignored_discounting | YES |
| margin_applied_to_base | 0.20 | wrong_profit, wrong_npv_unknown_method | YES |
| off_by_one_period | 0.40 | off_by_one_period | YES |
| tampered_inputs | 0.00 | tampered_inputs | YES |

## Limits (read before you rely on this)

- **The runs are scripted, not real model outputs.** They exist to test the grader on known mistakes. The next step is to point `run_harness.py` at workbooks produced by real agents.
- **It is one tiny task.** There is no desktop image, simulator or software clone. It shows the grading idea, not a full environment.
- **The tagger is rule-based.** It names failures it already knows about. A model-based tagger for unknown failures would be the next step.
- **Recalculation backend.** The grader uses LibreOffice if it finds it (on PATH, in the usual Windows or Mac install folders, or at `SOFFICE_PATH`). If not, it falls back to the pure-Python `formulas` package, so LibreOffice is optional. Set `FINANCE_ENV_BACKEND=formulas` or `libreoffice` to force one.

## Run it

```
pip install -r requirements.txt
python -m pytest -q tests
python run_harness.py
```

## Ideas to extend

- Add more tasks (a loan schedule, a balance sheet check) and tag failures across them.
- Plug in real agent runs and compare grader score against a human's judgement on a sample.
- Add a check for "right answer, wrong reason", such as an NPV that matches only because two mistakes cancel.
