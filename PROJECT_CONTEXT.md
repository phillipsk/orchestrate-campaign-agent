# Are the campaigns working? · Project context

**December 13, 2026** · The final December 13 release (built from `1ab7eff` and promoted to `main`) is documented in the [December 13 review](HANDOFFS/results/dec13-candidate.md) with its release digests, cost, and regression results (80/80 tests, 9,001/9,001 rejected mutations, CSV SHA-256 `d244a2a9078b34e153c0a72dd1e2c57ad89674d8ffebd6b781260aa60c867141`). The following record describes the December 12 control.

**December 12, 2026 ET · Engineering candidate frozen.** The working source is [phillipsk/orchestrate-campaign-agent](https://github.com/phillipsk/orchestrate-campaign-agent) on `main`. The implementation checkpoint is `cffa79f`. Viewer checkpoint `480b603` adds a portable dashboard and revises the README. The campaign engine and results are unchanged. [Stage 06](HANDOFFS/results/06-correction-and-freeze.md) gives the exact corrections, verification, limitations and rollback.

## Resume in a new session

> Start in the private checkout. Read the adjacent official checkout’s AGENTS.md and use its shared append-only log. Read PROJECT_CONTEXT.md, the latest dated decision, and the relevant original rule. Compare the private working revision and local CSV hash against the selected baseline. Keep the original data, prior reports and successful runs intact. Reopen a decision only for a reproducible failure, a changed requirement or measured improvement. State which decision, claim or test would change.

For a blind review, send only the [individual prompt](HANDOFFS/README.md) and original inputs first. Read prior predictions and this record after saving independent expectations.

For implementation work, follow the [README and dashboard refresh checklist](AGENTS.md#keep-the-readme-and-both-dashboards-current) before closing the pass. The integrator records the status of all three views with the verified revision and run.

## What this system decides

Each request has its own cutoff, objective, protected metric, permitted placements and remaining budget. A booking must be eligible, affordable and supported by the evidence available on that date. Keep unused money visible. Evaluate a future test against the remaining balance separately. Adding all requests into a portfolio would count alternative decisions about the same inventory more than once.

| Start here | What to verify |
| --- | --- |
| [README and system diagram](README.md) · [measurement methods](code/methods.md) | How the evidence leads to the recommendation and how the client decides what to test next. |
| [Project state](docs/PROJECT_STATE.md) · [architecture decisions](docs/adr/README.md) | The purpose of each check, earlier tradeoffs and the evidence that would justify a change. |
| [Handoffs and completed reports](HANDOFFS/README.md) · [synthesis](HANDOFFS/results/05-synthesis.md) | The review history, independent controls, industry and historical research, and implementation priorities. |
| [Initial handoff](CAMPAIGN_AGENT_HANDOFF.md) · [Claude findings](PEER_REVIEW_FINDINGS.md) | Earlier baseline. The [disposition table](docs/PROJECT_STATE.md#disposition-of-the-independent-review) maps findings to tests. |
| [Correction report](HANDOFFS/results/06-correction-and-freeze.md) · [verification procedure](HANDOFFS/06-correction-and-freeze.md) | Current evidence and the smallest safe way to repeat an investigation. |

## Local inputs and artifacts

- The official sibling `hackerrank-orchestrate-december26` is on `solution` at `44cc3a7`. Read `problem_statement.md`, `dataset/output_json.md` and `AGENTS.md` there. Its dataset supplies the private checkout’s ignored `dataset` link. The older official root CSV and archive are separate from the current private candidate.
- The current private `runs/output.csv` SHA-256 is `28e5dae7fabc4dd5bf6e1c29801dba79c82c9577be60be2b58198dfd567f2430`. Inspect `runs/scored.json`, `runs/sample.json`, `runs/evaluation/` and the [local dashboard](http://127.0.0.1:8765/) after starting `python3 dashboard/server.py`. A new clone requires the original inputs and either a live run or separately retained observations. Git alone does not contain the data or traces.
- Keep the required log and actual development exports separate. Follow the official transcript instructions before preparing any future upload. Private engineering documents are excluded from the portable code archive.

## Decisions and checkpoints

| December 12 ET | Evidence | Decision |
| --- | --- | --- |
| Original implementation `8bef5df`, review kit `c2a5ec0` | Claude’s 28 source-first decisions agreed on the bookings. Altered evidence exposed gaps. | Strengthen creative clearance, claims, dated terms, measurement and the evaluator. |
| Verified source `b21e158`, review baseline `ae331b2` | 37 worked, 500 scored, 34 focused tests, 8,230 altered copies. CSV `5b8d3bd4ce39b003d8f8cdd69b6c0071925731dde33b15bdeb2926d89c2f06e8`. | Preserve the control and commission independent reviews. |
| 11:13–11:22 a.m. · stages 01–05 | Six earlier systems, 16 blind creative predictions, 20 blind commercial predictions, 500 reconciled ledgers and actual tool-use tests. | Keep the optimizer. Correct specific client proposals and claims. Close the coverage, verification and clearance gaps. |
| Stage 06 · `cffa79f` | 30 plans changed in wording or evidence. No placement, dollar, balance or decision metric changed. All 500 ledgers reconciled. | Freeze after the [listed checks](HANDOFFS/results/06-correction-and-freeze.md). Preserve the controls and the engineering record in this private repository. |
| Reviewer view · `480b603` | The earlier package excluded the viewer. The new archive contains the four dashboard files and opens the included scored trace. | [Verify the portable dashboard](docs/PROJECT_STATE.md#portable-campaign-review). Preserve the original stage 06 package and use the new package for the updated README and case viewer. |

## What remains uncertain

OCR, frame sampling and script recognition can misread an asset. Shared planner and verifier rules can agree on the same mistake. Historical efficiency can change with spend. A priced test may lack power. The designer and reviewer use the same weights. Local checks cannot predict a leaderboard result.

Retain the current candidate unless new evidence changes a decision. The most useful future quality study would test previously unseen campaigns with and without model critique while holding evidence, terms and drafts fixed. Count unsupported claims, client usefulness, time and tokens per material correction. For each new pass, append a dated row with the implementation revision, CSV hash, evidence link, accepted or declined change, controls, residual risk and one next action. Preserve the original reviewer reports.
