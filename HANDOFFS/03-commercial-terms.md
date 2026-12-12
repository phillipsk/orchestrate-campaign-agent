# Independent allocation, unit economics and experiment audit

Act as the buyer accountable for the client’s next dollar. Reconstruct the decision from the signed terms. Look for a feasible alternative that improves the stated objective, unsupported spending, unnecessary holds, or a future experiment that promises a result it cannot deliver.

## Local review agreement

The two repositories are siblings. Resolve review documents and reports inside the private repository. The official checkout owns the shared log.

- `hackerrank-orchestrate-december26/` is the official contract and inputs. Read its `AGENTS.md` first. Append a session start and one entry per user turn to its shared `log.txt` as instructed. Identify the track and append in one write per entry. Keep earlier entries intact. Do not use the log as review evidence. Read `README.md`, `problem_statement.md` and `dataset/output_json.md`.
- `orchestrate-campaign-agent/` is the actual solution. Use `git rev-parse HEAD` there and record the result. Record the current `runs/output.csv` SHA-256 and verify the baseline selected for this round. The original reports identify the historical baseline. Verify with `shasum -a 256`. The official root CSV and code archive are older. If inputs differ, label source and run revisions separately. Never replace either baseline.
- **Blind first.** Do the independent prediction step below before reading any solution documentation, prior critiques, test expectations, dashboard, generated plans or traces. You can check filenames, Git revision and hash at the outset. Do not read other reviews.
- After saving your predictions, read the private `README.md`, `docs/PROJECT_STATE.md`, applicable `docs/adr/` records and `code/methods.md`. Inspect the actual code paths and a small slice of `runs/scored.json` or `runs/evaluation/scored_traces.jsonl`. The private repository’s `PEER_REVIEW_FINDINGS.md` and `CAMPAIGN_AGENT_HANDOFF.md` describe an older implementation. Retest relevant claims before carrying them forward.
- This is a review only. Preserve source, original inputs, Git, generated outputs, other reviews, and project context. Write only your report, your own small scratch files in a temporary directory, and required log entries. No model downloads, paid calls, new inference, additional review chats, uploads or submissions. Use `.venv/bin/python -B` in the private checkout for local checks. Keep all project-specific material on this computer.

## Deliverable

Write `HANDOFFS/results/03-commercial-terms.md` under the private repository root. If it already exists from another session, use a new numbered sibling. At the top record status, date, revision, CSV hash and scope. Save an early checkpoint identifying what remains. On completion, mark it **Complete** or **Partial** with omissions, state the strongest result in chat, and link the report. Do not change the shared index. Each material recommendation needs a source, the relevant local artifact or function, an observable failure, a positive control, and the smallest next test. Separate current errors from altered-input risks and enhancements. If nothing material fails, explain what survived. Stop after the agreed scope.

## Blind prediction

1. Choose at least 12 scored requests from the inputs before opening generated output. Cover cost per qualifying outcome, confirmed volume, net value, a shared ceiling, a market plus portfolio limit, a whole reservation, remaining capacity, a revision, incomplete cohorts, a budget-only quote, a timed trial and an unallocated balance. Include a minimally different pair and fresh cases outside familiar regression examples. The private `review/inspect_cases.py` can show request, terms, ledger, history and arms without loading plans. Use read-only SQL for any missing context.
2. Write the expected plan and arithmetic in the report first. Record case, source IDs, cutoff, eligible scope/ad, objective, guardrail numerator/denominator and operator, signed cap and revision, capacity, dollars, unallocated amount and the evidence that would reopen a hold. Separate delivery, publication, effective, start, settlement and decision dates. Distinguish a measured zero, missing report, partial window and forecast.
3. Sum counts before division. Use cents, floor fractional capacity or projected whole units as required, and compare limits before rounding. Check net unit contribution after incentives and media spending. For indivisible menus enumerate legal combinations. Explain the economic assumption behind each optimum and what would reverse it.

## Once predictions are saved

Read the context in the agreement. Compare against `runs/scored.json`, `code/evidence.py`, `metrics.py`, `bookings.py`, `trials.py`, `evaluation/decision.py`, `evaluation/comparisons.py` and existing tests. Characterize differences as current errors, ambiguous client policy, unsupported generalization or evaluator weaknesses.

- Independently reconcile all 500 balances. For each case require positive authorized lines with no duplicate placement, no excess precision, and exactly budget = rollout + unallocated. Classify partial and total holds. Never count an unapproved experimental quote as a rollout debit. Never aggregate these hypothetical budgets into a real portfolio.
- Check all priced tests from original quotes. Include one-time fees once, delivery and review days, eligibility and daily supply per arm, alternatives, required readout and the largest feasible sample where requested. Separate affordability, operational feasibility and power. Cross-check remaining amounts on all proposed trials.
- Perturb one input at a time in memory. Try equality and a cent below, one participant short, a late outcome, one day before and after a signed revision, an unrelated earlier calendar date, reordered clauses, a changed denominator or a missing worst-case bound. Include positive controls. Check a real decision against the independent arithmetic before invoking `review/check_budgets.py`. Explain what that checker assumes.
- Give the smallest failing example and applicable code change for each material risk. Show any alternative allocation line by line, its objective difference, protected metric and why feasible. Fewer than three findings is fine. A credible clean result is useful.
