# Next review and stopping rule

The two review passes below are complete for the December 12 baseline. Read the [correction report](../HANDOFFS/results/06-correction-and-freeze.md) before repeating either one. Use a fresh report name and start with a specific new failure or changed input.

Use one integrator and a fresh reviewer with a narrow question. A second model can help expose assumptions when it is given original sources first. Repeated votes on the same explanation are poor evidence of correctness.

## Before the next edit

Use the private checkout. Start a session entry in the adjacent official checkout’s single append-only development log. Follow its AGENTS.md for every user turn and child session. Keep the original data and prior run intact. Write candidates to new ignored directories. The prior findings apply to an older revision. Read them after recording independent predictions.

### Pass A · Independent media and wording audit

> Act as a skeptical campaign buyer. Read the official problem statement, JSON guide and the original briefs, scopes, handoffs, served windows and media. Before reading a plan, choose a sample of restricted deliveries including a text-only placement, gallery, language change, crop, time-limited video, and borderline scene score. Include at least one passing and one blocked control per family. Predict clearance, required cue, exact location or timestamp and the consequence for this booking. Then compare with the latest plan and trace. Remove an essential cue and weaken one model score at a time on copies. Report each false approval, false hold and unnecessary abstention with evidence and dollars at risk. Identify any conflict between a caption and image. Keep client approvals specific to the request. Return a short list of actionable counterexamples, including the smallest reproduction. Make no edits to source or generated outputs.

### Pass B · Commercial terms and tests

> Derive the binding cap, residual balance, authorized status and earliest valid readout from source records. Cover a local versus combined limit, shared ceiling, capacity cap, indivisible block, signed revision, incomplete cohort, budget-only quote, and timed roster. Paraphrase each key clause before inspecting what the planner does. Test boundary equality, one cent less, one person less and a one-day publication shift. Try to make an incorrect decision pass the evaluator without violating the source identity check. For each proposed creative test, compare the treatment with the actual control. Flag duplicates, transferred peer offers or two simultaneous changes. Return the request ID, evidence IDs, expected and actual answer and the smallest reusable test. No file edits apart from the required shared log.

## Integrator checklist

1. Reproduce a claim with an unchanged positive control. Classify a wrong plan separately from a verifier gap, exposure under hypothetical inputs or a presentation preference.
2. Change the smallest general rule that explains the failure. No request ID, filename, approved-ad list or worked answer enters the planner. Commit a regression control with the change.
3. Generate a candidate with fresh local models. Run the worked check, unit suite, altered traces, budget check and portable replay described in the README. Review all failures before replacing any baseline.

```sh
.venv/bin/python code/main.py --scored --vision --studio --run-dir runs/candidate
python3 review/compare_runs.py runs/candidate/scored.json --baseline runs/scored.json
python3 review/check_budgets.py runs/candidate/scored.json
SCORED_TRACES=runs/candidate/evaluation/scored_traces.jsonl python3 -m unittest discover -s tests
python3 tests/check_evaluator.py runs/candidate/scored.json
python3 code/main.py --scored --replay runs/candidate/evaluation/scored_traces.jsonl --run-dir runs/candidate-replay
cmp runs/candidate/output.csv runs/candidate-replay/output.csv
```

4. If a model, model input or environment changed, repeat live inference in another directory. Compare decisions first, then test design, claims, citations, hypothesis retention, total calls and tokens. A changed ledger causes the comparison tool to exit nonzero for investigation. A byte-identical replay alone establishes no live stability.
5. Complete the [README and dashboard refresh checklist](../AGENTS.md#keep-the-readme-and-both-dashboards-current). Record what changed and why in [project state](../docs/PROJECT_STATE.md). Reopen an [architecture decision](../docs/adr/README.md) only if a counterexample undermines its assumptions.

**Stop** when every known material failure has a regression check, all controls pass, every dollar change has source-backed justification, and another independent review finds no new decision-changing error. Reserve time to inspect the actual media and explain a few contrasting cases. Avoid another unrestricted rewrite. A future deployment would need new labeled creatives, an approval workflow and monitored live outcomes.
