# Campaign agent review and implementation handoff

**Historical snapshot.** Start with the [current project context](PROJECT_CONTEXT.md) and [independent review prompts](HANDOFFS/README.md). The implementation and run described below predate the independent review.

**December 12, 2026 · HackerRank Orchestrate · Are the Campaigns Working?**

## Current status after implementation

**Ready for participant review.** The baseline findings below are historical. The implementation is now at `8bef5df` in the private repository. Start with the [dashboard](http://127.0.0.1:8765/), [current architecture and run commands](README.md) and [research and worked decisions](code/methods.md). For the independent cross-provider review, use [Start Claude review](START_CLAUDE_REVIEW.md). Leave the rest of this historical review until the reviewer has recorded their own findings.

| Measure | Initial review | Current review |
| --- | ---: | ---: |
| Worked examples matching placements and balance | 37/37 | 37/37 |
| Completed comparisons addressed | 92/96 | 96/96 |
| Paired approval changes that switch the funded ad | 0/15 | 15/15 |
| Distinct images or video frames inspected | 127 | 305 |
| Distinct rationales across 500 plans | 3 | 500 |

The revised rollout differs on 77 requests when comparing ad, scope, dollar amount and remaining budget. There are 149 positive balances, including four full holds. These are separate decisions. The counts describe behavior and coverage. They do not estimate an official score.

The evaluator passed all 500 cases locally. It rejected 7,523 deliberately corrupted copies across 46 categories. Three independent development reviewers covered booking and timing, creative evidence and experimental attribution, and source validation. The runtime designer and reviewer have different prompts and share one model. Of 121 proposals, 69 retained a model-generated hypothesis after review. Each proposal still specifies both arms and the decision rule. The usage report (local `runs/evaluation/usage_report.md`) records 173 local language calls, 47,070 tokens and USD 0 metered model cost. Both portable replay and fresh model inference from an extracted archive reproduced the exact CSV.

### Four decisions worth checking

- [Booking options in 442](http://127.0.0.1:8765/?case=case_442&view=decision) leave $20 unallocated. Each market has to clear its own ceiling even if the combined rate looks attractive.
- [Approved crop in 638](http://127.0.0.1:8765/?case=case_638&view=assets) permits the $150 booking. [Locked artwork in 639](http://127.0.0.1:8765/?case=case_639&view=decision) requires a full hold. The measured historical comparison used the original artwork.
- [Case 640](http://127.0.0.1:8765/?case=case_640&view=tests) isolates translation. [Case 641](http://127.0.0.1:8765/?case=case_641&view=tests) changes the button too. The larger outcome difference cannot be credited to the translation alone.
- [Case 433](http://127.0.0.1:8765/?case=case_433&view=tests) has two affordable slots. Only the accelerated one produces a settled result by the deadline. Check power separately.

### Remaining work

1. Review the images and wording behind these decisions. OCR and frame sampling may miss details. The spend ranking assumes historical efficiency continues within capacity. Text parsing is tailored to the supplied account terms.
2. Close the participating coding sessions before exporting. Follow [the challenge trace instructions](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/agent_trace_instructions.md) and include related child sessions. Review copies for unrelated app or browser inventory, personal paths, private commentary, credentials and screenshots. Use [the scanner](scripts/review_traces.py) as a first pass. Label and log any redactions. Preserve the original local files.
3. Assemble the transcript using the reviewed log and reviewed exports. The code archive (local `code.zip`) and CSV (local `output.csv`) are ready. The [official challenge page](https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working) countdown on December 12 agrees with December 13 at 7:30 AM EST. Confirm the live countdown before uploading. The page gives a one-hour interview window after a successful submission, with 30 minutes on camera. Choose a time that leaves room for both upload and interview. Browser upload and MCP-assisted upload are available. Nothing has been submitted.

---

## Original baseline review, retained for comparison

**Initial recommendation — keep the baseline and hold submission.** One implementation agent should own the next pass. Use a second reviewer to challenge the resulting decisions against the source data. The sample allocations and packaging work well. The main risk is making a confident recommendation from the wrong evidence.

**First 90 minutes.** Spend about 30 minutes making the evaluator reject unsupported decisions, 45 minutes fixing whole bookings and signed contribution rules, and 15 minutes checking the 37 examples and 20 affected requests. If time gets tight, finish those checks before expanding creative analysis. Use the remaining time for signed evidence, creative eligibility and client explanations. Reserve the final two hours before the verified cutoff for review, packaging and upload.

## Start here

Work from the folder containing this file. The starter checkout is [hackerrank-orchestrate-december26](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/README.md) at `44cc3a7` on `solution`. Read its [agent rules](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/AGENTS.md), [problem](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/problem_statement.md), JSON guide (local `dataset/output_json.md`), [submission guide](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/SUBMISSION.md) and [trace instructions](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/agent_trace_instructions.md).

Edit the private [implementation](README.md) on `main`, reviewed at `5f409b6`. Its ignored `dataset` link points to the starter. Keep the official data intact. Append actual prompts, summaries, actions and context for each turn and subagent to the single starter `log.txt`. Label redactions. Keep transcripts, datasets, runs and upload files local.

The saved challenge page lists **December 13 at 7:30 AM EST** for submissions. Live verification was unavailable. Check the [December challenge](https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working) before scheduling the final upload and interview. The saved interview timestamps conflict. Reserve time for export, review and the camera-on interview.

## What the baseline establishes

- A fresh extraction of `code.zip` ran all 500 scored requests with Swift, Apple Vision and FFmpeg on this Mac and reproduced the exact CSV bytes. Every plan matched its archived trace. All eight SQLite databases passed integrity checks. The scored run used 127 image or frame inputs and zero generative model calls.
- All **37/37** sample allocations matched the supplied examples by ad, scope, amount and remaining budget. All 270 reference placement metrics were present and their primary and secondary values agreed within 0.0051. There were 256 extra rows and ten primary units labeled `outcomes` where the example uses `count`. Check which rows help explain a decision.
- The local evaluator accepted **500/500** empty plans in a negative test. I cleared the allocation, metric, citation, creative and comparison arrays, blanked the rationale, and returned the full budget while retaining the original evidence. It also accepted invented source IDs for all 500 plans. These experiments ran on in-memory copies. The original checks do catch overspending and unknown funded ads.
- The 500 scored outputs use only three rationale strings. There are five distinct suggested edits across 325 creative recommendations. The dashboard repeats the structural pass count. The official score is unknown.

## Next assignment

Start with the evaluator and the two booking rules below. Deliver that change as one independently verifiable checkpoint before expanding model use. These are diagnostic examples derived from supplied evidence. Keep case IDs and sample answers out of production logic. Fix the agent and regenerate outputs through its entry point.

### 1. Make failures visible

In [the evaluator](code/evaluation/main.py#L14), reload the request and necessary source records by ID. Check report definitions, cutoff, scope, metric arithmetic, claim support and required comparisons. Give each case a reasoned verdict. Distinguish a justified hold from an empty answer. Require an explicit reason for inapplicable checks. Expose unresolved evidence for review.

Test blank plans, invented citations, changed metrics, missing comparisons, a timestamp outside the served window, and a fabricated one-cent test price. Recompute test cost from the source. Preserve legitimate zero-spend cases. Compare sample allocations separately from explanation and test quality.

### 2. Correct the planner

In [retrieval and measurement](code/main.py#L35), collect applicable snapshots, the client brief, report definitions and dated approvals. Resolve supersession within each rule while preserving independent constraints. In [allocation](code/main.py#L193), choose the feasible option using the requested objective. Keep decimal arithmetic for money. The first two rows below account for **19 confirmed errors** across 20 requests. This count covers only the two booking rules checked against explicit client instructions.

| Evidence to exercise | Acceptance check |
| --- | --- |
| Whole bookings · 10 of 10 split incorrectly | In `case_54`, signed quotes 713 and 715 project 11 versus 7 retained orders after rounding down. Book $150 on ad_41 and hold $10. The current $71 plus $89 split violates both exclusivity and block size. |
| Net reservations · 9 of 10 profitable opportunities skipped | In `case_59`, ad-limit_737 yields 21 × ($9.20 − $0.55) − $135 = $46.65 net versus $26 for the alternative. Fund ad_101. In `case_470` both returns are negative. Keep the full balance there. |
| Snapshot selection and limits | In `case_323`, the later operational count of 27 includes duplicates. Signed reports 2200 and 2199 give 13 versus 17 at equal spend. Choose ad_05. In `case_100`, clearance 494 raises the provisional $75 cap to $95. |
| Uncertainty | Spanish misroutes range from 0–2% in `case_642` and 1–3% in `case_643`. Apply the requested worst-case 2% ceiling. Preserve the pending observation separately from its bounds. |

### 3. Bring creative evidence into the decision

The [current flow](code/main.py#L323) allocates before the planner receives the media observations. Across 15 pairs with different signed handoffs the same ad IDs and amounts won within every pair. Extract requirements from the question, brief and signed limit text. Inspect the served asset, audience language, actual playback window and required cues before authorizing spend. Keep peer benchmarks separate from fundable ads.

- In `case_78`, the signed clearance requires a white shoe. In `case_588`, it requires black. I checked the white ad_219 (local `dataset/media/nike/air-monarch-on-and-off-field-1362780035846833.jpg`) and black ad_218 (local `dataset/media/nike/air-monarch-work-3422506447952881.jpg`) images. Both plans currently fund white.
- In `case_638`, the top 76% crop removes the conflicting store address. In `case_639`, the locked full image requires holding the $150. Of 22 timestamped recommendations with segment records for the funded placement, ten cite a time outside all reported windows. In `case_391`, 00:01 precedes the served 4.9–10.5 seconds.
- Use a language or vision model selectively for ambiguous instructions and visual claims. Require source IDs and observed cues in structured results. Validate against the supplied records before spending. Keep calculations and final constraint enforcement in code. Measure accuracy, latency and costs on a small varied set before using a paid service for the full run.

### 4. Complete the client answer

- [Comparisons](code/main.py#L141) omit four of 96 recorded scored tests. Inspect cases 52, 219, 541 and 596. Explain mixed cohorts separately when pooling is unsound. Use assignment audits to limit causal claims. Cite spend, qualifying counts, secondary numerators and denominators, and how the finding changes the decision.
- [Proposals](code/creative.py#L50) need to handle a future test even when rollout is zero. Sample 34 requires it. Samples 636 and 637 both need $50. Their balances imply $10 spare and a $20 shortfall, respectively. All six scored requests with signed day-zero schedules lack cost and deadline judgments. In case 433, the $22 accelerated slot settles February 25 and the standard slot misses. In case 426, $46 fits but December 14 misses the December 13 review.
- Explain the chosen placement, strongest rejected alternative, binding constraint, withheld balance and what new evidence would change the plan. Connect each claim to a record. Show results and gaps from the selected run in the [dashboard](dashboard/index.html#L30), including which checks actually ran.

## Reproduce and finish

Run these commands from `orchestrate-campaign-agent/`. The separate review directories preserve the dashboard baseline.

```sh
python3 code/main.py --limit 37 --vision --run-dir runs/review-samples
python3 code/evaluation/main.py runs/review-samples/sample.json
python3 code/main.py --scored --vision --run-dir runs/review-scored
python3 code/evaluation/main.py runs/review-scored/scored.json
```

Compare sample outputs to `dataset/sample_output.csv` using normalized placements and separate checks for requested analysis. Report regressions and unresolved cases. Have an independent reviewer check changed decisions against raw evidence, including a control where the correct action is to withhold.

Before packaging, update [the packager](scripts/package.py#L15) to compare each CSV plan with its trace and rerun checks. Its current validation trusts stored flags. Preserve the `agent-trace/` prefix with tool subfolders when adding reviewed exports. Rebuild the reports, scored traces and usage counts from one final run. Verify a fresh archive replay. After relevant sessions close, review staged challenge-only exports including the review agents, document privacy edits, and create the transcript ZIP with `log.txt` and `agent-trace.zip` at its root. Leave final submission to the participant’s explicit approval.
