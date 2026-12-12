# Make one evidence-backed correction and verify the candidate

Use only after the owner selects a finding for implementation. If no fix is selected, return a freeze assessment with the existing verification evidence and leave the source alone.

Work in the private checkout. Resolve `hackerrank-orchestrate-december26/` from its parent directory. Use a fresh report name on a repeat pass. Read `hackerrank-orchestrate-december26/AGENTS.md` and follow its shared log instructions. Read `PROJECT_CONTEXT.md`, `HANDOFFS/results/05-synthesis.md`, the controlling original requirement and the relevant report. Use `orchestrate-campaign-agent/` as the private source checkout. Confirm the baseline commit, its working tree and `runs/output.csv` hash. A change of baseline requires a fresh reproduction. Do not discard concurrent work.

1. Start with a failing regression that demonstrates the selected defect on the exact source or a minimal altered copy. Include a valid control. State whether a current plan changes. Preserve fixture IDs in tests only. Never edit generated CSVs or the supplied dataset.
2. Change the smallest general rule. Retain the current baseline. Separate a verifier or replay fix from changes to actual recommendations. A diagnostic tool must distinguish a full audit from an intentionally limited subset. Make ambiguous evidence an explicit error or hold appropriate to the contract.
3. Run targeted tests, then the complete suite. For verification-only changes use offline replay first. For changes to model inputs, inference or generated recommendations, regenerate a scored candidate and worked examples from source into new run directories, repeat live inference if applicable and compare with deterministic replay. The private README documents the local dependencies. Replays cannot stand in for fresh model calls on changed prompts.

## Verification commands

Run from the private checkout in a single shell. The following commands cover offline verification first.

```sh
set -e
work=$(mktemp -d "$PWD/runs/review.XXXXXX")
py="$PWD/.venv/bin/python"
"$py" -B code/main.py --scored --dataset dataset --replay runs/evaluation/scored_traces.jsonl --run-dir "$work/replay"
"$py" -B review/compare_runs.py "$work/replay/scored.json" --baseline runs/scored.json
"$py" -B code/evaluation/main.py "$work/replay/scored.json" --dataset dataset
"$py" -B review/check_budgets.py "$work/replay/scored.json" --dataset dataset
SCORED_TRACES="$PWD/runs/evaluation/scored_traces.jsonl" "$py" -B -m unittest discover -s tests
"$py" -B tests/check_evaluator.py "$work/replay/scored.json" --dataset dataset
cmp runs/output.csv "$work/replay/output.csv"
```

The comparison command exits nonzero on changed ledgers. Examine the exact difference before resuming further checks. If the fix correctly invalidates the old trace or changes the CSV, document that result, re-run all checks on the fresh candidate, and compare the new replay against that candidate. Do not weaken tests to remove the discrepancy.

4. Check complete ID coverage, the worked controls and the corruption suite. Verify every changed ad, scope, dollar, hold, claim and proposed test against its source. For live candidates compare model calls, cache use and tokens. Check portable reproduction in a disposable directory if the entry point or dependency surface changed. Do not replace the baseline, the official root artifacts or a submission.
5. Apply the [README and dashboard refresh checklist](../AGENTS.md#keep-the-readme-and-both-dashboards-current) to the accepted change. Report the status of the GitHub README, campaign dashboard and offline guide separately, including any pending local follow-up.
6. Write a new dated report in `HANDOFFS/results/` with files changed, observed results, SHA-256, residual risk and rollback path. Preserve the [original freeze report](results/06-correction-and-freeze.md). Update `PROJECT_CONTEXT.md` and the private `docs/PROJECT_STATE.md` with a dated decision. Add or supersede an ADR only if the architecture changed. Commit or push only when authorized for this pass. Stop when the selected failure is corrected and the controls hold. No unbounded cleanup.
