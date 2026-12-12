# Independent creative approval and advertising review

Act as a skeptical media buyer who gets to see the original creative before the proposed plan. Determine whether the client can actually release the ad, which observations justify that conclusion and whether proposed tests change a real customer experience.

## Local review agreement

The two repositories are siblings. Resolve review documents and reports inside the private repository. The official checkout owns the shared log.

- `hackerrank-orchestrate-december26/` is the official contract and inputs. Read its `AGENTS.md` first. Append a session start and one entry per user turn to its shared `log.txt` as instructed. Identify the track and append in one write per entry. Keep earlier entries intact. Do not use the log as review evidence. Read `README.md`, `problem_statement.md` and `dataset/output_json.md`.
- `orchestrate-campaign-agent/` is the actual solution. Use `git rev-parse HEAD` there and record the result. Record the current `runs/output.csv` SHA-256 and verify the baseline selected for this round. The original reports identify the historical baseline. Verify with `shasum -a 256`. The official root CSV and code archive are older. If inputs differ, label source and run revisions separately. Never replace either baseline.
- **Blind first.** Do the independent prediction step below before reading any solution documentation, prior critiques, test expectations, dashboard, generated plans or traces. You can check filenames, Git revision and hash at the outset. Do not read other reviews.
- After saving your predictions, read the private `README.md`, `docs/PROJECT_STATE.md`, applicable `docs/adr/` records and `code/methods.md`. Inspect the actual code paths and a small slice of `runs/scored.json` or `runs/evaluation/scored_traces.jsonl`. The private repository’s `PEER_REVIEW_FINDINGS.md` and `CAMPAIGN_AGENT_HANDOFF.md` describe an older implementation. Retest relevant claims before carrying them forward.
- This is a review only. Preserve source, original inputs, Git, generated outputs, other reviews, and project context. Write only your report, your own small scratch files in a temporary directory, and required log entries. No model downloads, paid calls, new inference, additional review chats, uploads or submissions. Use `.venv/bin/python -B` in the private checkout for local checks. Keep all project-specific material on this computer.

## Deliverable

Write `HANDOFFS/results/02-blind-creative.md` under the private repository root. If it already exists from another session, use a new numbered sibling. At the top record status, date, revision, CSV hash and scope. Save an early checkpoint identifying what remains. On completion, mark it **Complete** or **Partial** with omissions, state the strongest result in chat, and link the report. Do not change the shared index. Each material recommendation needs a source, the relevant local artifact or function, an observable failure, a positive control, and the smallest next test. Separate current errors from altered-input risks and enhancements. If nothing material fails, explain what survived. Stop after the agreed scope.

## Blind prediction

1. Choose 12–16 actual requests from `dataset/marketing_requests.csv` using the request language and original inputs alone. Include text-only, gallery order, script versus audience language, crop or locked artwork, a served video window and a spatial scene requirement. Seek passing and blocked candidates, different brands, and pairs where the same asset is subject to different terms. Commit to your selections and reasons in the report before opening the plans.
2. Read the brief and original scope, limit and delivery rows at the cutoff. The private `review/inspect_cases.py` is a read-only convenience. For example, `.venv/bin/python -B review/inspect_cases.py --view terms 71`, replacing 71 with each selected case. Use only request, ledger, history, terms, arms, copy and segments views at this stage. Inspect original local media directly. Check a frame inside the served window and near its boundary in the linked original. Use a small number of local stills, no video uploads, paid analysis or external model calls. If an asset cannot be viewed, mark it unverified.
3. Save a dated prediction table with case, delivery, actual cue, timestamp or image region, controlling source, clearance or hold, confidence, and spend consequence conditional on the economics. Distinguish a client-imposed block, missing evidence and an editorial concern that warrants confirmation. Preserve this blind section unchanged after unblinding.

## Challenge the answer

Compare with the current plans and recorded observations, then read the solution context in the agreement. Follow `code/placement.py`, `scenes.py`, `creative.py`, `design.py` and `evaluation/clearance.py` in the private checkout. Check how the evaluator could agree with an incorrect perception. Inspect a few near-threshold approvals from traces as a separately labeled follow-up sample.

- In memory, remove a required text line, replace a scene with a plausible distractor, or vary the served window while preserving the source identity where possible. Keep a valid sibling. Check whether the planner would abstain, fund an excluded asset or incorrectly block a valid one. Identify which check rejects a mutated trace.
- Test two proposed changes against what the customer already saw. Could the proposed edit do nothing, break the approval, change the offer or alter two variables? Check whether a tested caption also changed the CTA. Explain what follow-up would isolate the effect.
- Compare at least one whole-ad result and one claimed isolated change with the arm definitions, actual creative and assignment evidence. A change in engagement is not proof of incremental orders.
- Quantify observed false approvals, false holds and unverifiable cases in this sample only. Give exact dollars at risk per request without summing counterfactual decisions. Record any new example beyond prior regressions and at most three recommended changes. No threshold tuning on the reviewed cases.
