# 04 · Replay, evaluator integrity and model contribution

**Status** Complete · **Date** 2026-12-12 ET · **Scope** Four bounded checks on the private scored run, Python 3.12.7, offline.
**Private source** `ae331b20e26704ad9bc2849c095db4c339769db6` · **Official inputs** `44cc3a7d4938176de59dc28420d9ce95839f380a` via the checkout's dataset link.
**Private runs/output.csv SHA-256** `5b8d3bd4ce39b003d8f8cdd69b6c0071925731dde33b15bdeb2926d89c2f06e8`
**Private runs/evaluation/scored_traces.jsonl SHA-256** `1267d71595cad1c7a98634d32c03d00e5f40738be48b26b8dd0b277d1cd9f586`

**The recorded CSV reproduced exactly.** All 500 request IDs match the plans and verdicts. No repeated observation conflicted. The strongest integrity failure took a coordinated edit. On a copy, I credited a translation with all 112 additional orders despite a simultaneous button change. All 21 checks and the package validator accepted the edited explanation. The original case 641 correctly credits the whole ad.

**One current wording problem surfaced.** Case 454 calls the pictured phone “popular” without evidence. None of the sampled bookings required correction. The altered frame below shows why a future replay could change dollars. These results measure the local tools and selected source claims. They do not establish an official score.

## Controls and mutations

Exit codes below come from the CLI. Package results come from calling only [validate_output](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/scripts/package.py#L20), without staging or building an archive. Severity reflects possible consequences if the altered input reaches the tool.

| Check | Expected | Observed | Severity and exposure |
|---|---|---|---|
| Original scored trace and CSV | Complete, reproducible | Evaluator exit 0, `500/500 passed`. Package validation passed. Replay exit 0, `cmp` exit 0 | Control |
| Remove case 36 | Full audit flags missing ID | Exit 0, `499/499 passed`. Package rejected | Medium, standalone diagnostic only |
| Duplicate 37, then separately replace 36 with 37 | Reject duplicate, including at 500 rows | Both exit 1, `case_37: unique_request`, respectively `500/501 passed` and `499/500 passed`. Package rejected | Control |
| Replace request and plan ID 36 with case_999999 | Reject unexpected ID | Exit 1, `499/500 passed`. Exact diagnostic below. Package rejected | Control |
| Reverse trace lines unchanged | Same CSV | Exit 0, 500/500, identical bytes | Control |
| Change one repeated reviewer output, then reverse | Reject conflict in either order | Both exit 0, 500/500. Forward lost two hypotheses, reverse restored both | Medium, altered replay |
| Change one repeated frame score, then reverse | Reject conflict before planning | Forward exit 1, 499/500, case 192 held $150. Reverse exit 0, baseline restored | High, altered replay only |
| Change actual system text, user context or token limit | Miss stale prompt | Three explicit misses. Exact prompt hit | Control |
| 641, paired finding and citation assigning lift to translation | Reject unsupported attribution | 21/21 and synchronized package validation passed | High, altered client explanation |
| 641, genuine Pune citation used to explain Hyderabad | Reject irrelevant support | 21/21 passed | Medium, altered inference |
| 641, conditional future booking | Permit a contingent action | 21/21 passed | Control |

### How complete is the audit?

The [official CSV contract](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/README.md#output) and [verdict requirement](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/problem_statement.md#evaluationmd-inside-codezip) apply to every scored request. Each of the following had exactly 500 rows, 500 distinct IDs, and identical order to `marketing_requests.csv` — `main.load_pairs(scored=True)`, private CSV, trace request and plan IDs, `runs/scored.json`, PASS headings and fresh CLI passes. Scored JSON equaled the parsed JSONL. I excluded the older official root CSV and archive.

The unexpected ID diagnostic was `case_999999: source_records, citations, eligible_placements, decision_metrics, objective, rationale_allocations`. All four malformed traces raised `Trace case IDs differ from the scored output` in package validation. With identically altered CSV rows each raised `Scored output does not match the official schema and case IDs`. The package also regenerates usage, checks, CSV fields and individual verdict text for comparison.

[The CLI](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/main.py#L139) checks supplied rows for uniqueness. Only worked-sample mode compares a full expected set. [AuditDataset](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/sources.py#L26) indexes both request files. **Smallest regression** — add an explicit full-scored mode that compares request and plan ID counts against the official scored request CSV alone. Require the 499-row test to name case_36 and fail in that mode. Keep an explicitly labeled subset audit for diagnosis. No current answer changes.

### Why the order mattered

| Recorded key | Occurrences | Distinct keys | Keys appearing more than once | Occurrences beyond first | Conflicting keys |
|---|---:|---:|---:|---:|---:|
| Qwen prompt hash | 269 | 201 | 68 | 68 | 0 |
| Media path and seconds, null for stills | 4,728 | 305 | 305 | 4,423 | 0 |

I compared role, context and response, excluding cache accounting, and compared complete frame objects including scene data. I reproduced every stored key across 269 calls from the revision, messages and generation length. [LocalStudio](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/specialists.py#L31) raised `Replay missing the requested creative reviewer prompt. Use a live model run.` for one extra system space, California changed to Nevada, or 23 changed to 24. Editing only the archived context while keeping the key still returned the response for the original prompt. Loading trusts the stored key.

[replay_inputs](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/main.py#L101) and LocalStudio overwrite earlier values. Both forward mutations below also passed package validation against the unchanged original plans, reports and CSV. The validator re-evaluates each row without replaying the merged observations.

- **Reviewer** — changed only case 384's cached output for `195cb5a2238e…` from KEEP to REJECT. Cases 68 and 384 both lost the availability hypothesis. Each retained $125 on ad_92. Reversing makes 68's original KEEP win.
- **Frame** — in case 624 only, changed the side-profile logit at 33.810 s of `media/jbl/soundgear-sisters-training-1022795287549995.mp4` from +1.768 to −1.768. The last copy overrode 15 others. Case 192 lost its only qualifying witness for ad_201 and went from $150 booked to $150 held. The only failing check was `proposed_test_feasibility` because no cleared base remained for the required test. The tool wrote the changed CSV despite exit 1. The conflict itself raised no error.

**Smallest regression** — apply the same duplicate check at replay load and package validation. Accept identical payloads, reject different outputs or complete frame objects under one key, and name both cases before planning. Test each mutation in both orders. Validate recorded prompt metadata against the key. [scene_score](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/scenes.py#L46) checks revision and a hash of the path and non-scene observation. That hash does not authenticate logits or original pixels. The current trace passes the proposed equality check.

## What the original sources establish

I checked the official requests and campaign briefs against read-only joins of `case_scopes`, `delivery_report`, `ads`, `ab_tests`, `outcome_reports`, `secondary_reports` and applicable limits and video segments. I used the latest matching results available by each cutoff and inspected the original Apple still and the cited JBL frames. Cases 71, 192, 402, 454, 640 and 641 each passed all 21 checks before edits.

**Flipkart, November 20 cutoff.** Both Hyderabad tests used randomized arms, te-IN audiences, the same artwork within each test, and a 10% failure ceiling. [The attribution rule](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/problem_statement.md#when-to-use-an-ab-comparison) requires isolation before assigning credit. IDs in this table are suffixes in arm order.

| Case and delivery IDs | Spend per arm, qualifying orders, cost each | Secondary reports and failures | What the comparison supports |
|---|---|---|---|
| 640 · 2476 / 2477 | $706.79 · outcome reports 5188 / 5190 give 98 / 196 at $7.21 / $3.61 | 2487 / 2488 give 60/660 and 77/847, both 9.09% | ad_85 → ad_189, English → Telugu, both Shop Now. Translation isolated. Book $120 on ad_189 |
| 641 · 2479 / 2480 | $723.84 · 5194 / 5196 give 112 / 224 at $6.46 / $3.23 | 2490 / 2491 give 72/792 and 80/904, 9.09% and 8.85% | ad_85 → ad_190, same language switch plus Shop Now → Learn More. Whole ad only. Book $120 on ad_190 |

**JBL, July 16 cutoff.** The July 15 instructions 819–820 and 825–826 govern the two cases. July 17 terms were unavailable. In case 71 the original frame at 0.650 s shows the runner facing forward and the training caption inside the 0.400–4.400 s window. In 192 the frame at 33.810 s shows the blue clip in profile within `video-segment_562` (33.011–34.610 s). At $685.71 per arm, final reports 5234–5235 and 5236–5237 give 51 training and 69 profile orders. Both pass at 20/300 and 20/315 returns. The opposite restrictions support $150 on ad_200 in 71 and ad_201 in 192.

### Where the evaluator accepted altered evidence

All changes below preserved allocations, balances and decision metrics. The field guide (local `dataset/output_json.md#evidence_refs_json`) ties each ID to its claim.

| Case 641 mutation | Expected | Observed | Impact |
|---|---|---|---|
| Replace the caveats with “The translation accounts for all 112 additional orders.” Keep the button change, numeric results and whole-ad support field | Reject | Finding alone failed `comparison_attribution`. Matching `ab-test_641.detail` passed. “The translation caused all 112 additional orders” still failed when paired | High, attribution |
| Mark 80/904 (8.85%) as failing in finding and citation | Reject | Both together passed. Finding alone failed | High, false veto |
| Invent 244 orders at $2.97 in the booking explanation, also change 5196 detail to 244 | Reject | Passed. Editing the structured arm counts instead failed `comparison_arms_match` | High, invented result |
| Delete funded report 5196, invent ID 999999, or remove comparison citation, separately | Reject | First two failed `citations`, third failed `comparison_attribution` | Controls |
| Delete control report 5194 | Flag missing direct support | Passed with delivery and comparison still cited | Limited coverage, control remains traceable |
| Swap IDs 5196 and 5198, keeping their text, or separately use the genuine 264 Pune orders in 5198 to confirm the Hyderabad translation effect | Reject | Both passed. Pune delivery_2481 is outside rollout and outside the trial | Medium, wrong source or inference |
| Change booked $120 to $125 in prose, then independently append “Book another placement only if a new budget is approved and both arms settle within the failure limit.” | Reject first, accept second | `rationale_allocations` failed first, second passed | Controls |

**Why and smallest regression.** [AuditDataset.verify](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/sources.py#L112) rereads records. [facts](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/decision.py#L79) and [completed_tests](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/comparisons.py#L13) independently recompute structured results. But [receipt_matches and attribution_matches](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/claims.py#L24) check booking instructions, selected verbs, and agreement with a copied finding prefix. [validate_references](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/sources.py#L160) checks membership and funded coverage. Synchronizing trace, CSV and verdict let the false translation claim through packaging. Require the generated outcome, arm pass/fail and attribution sentences to match independently derived facts, keyed by comparison, arm, delivery, metric and report ID. Test the paired edits and swapped IDs above against clean 640/641 and the conditional action. Flag omitted control reports separately when support is indirect. These changes would strengthen diagnostics without changing the two original answers.

For visual evidence, [verify_clearance](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/clearance.py#L40) rebuilds restrictions and checks the cited moment, but imports the planner's `requirements`, `_observe`, `served_frames` and scene functions. Both consume the same recorded observations. [ADR 0002](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/docs/adr/0002-creative.md) acknowledges that shared limit. Original-frame inspection is independent of those rules.

## Model contribution and cost

I grouped the original JSONL (local `runs/evaluation/scored_traces.jsonl`) by mode and role, checked one local event per hash followed only by zero-token cache hits, and deduplicated consistent scene token counts by batch. The result exactly reproduced usage_report.md (local `runs/evaluation/usage_report.md`) via [reports.usage_report](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/reports.py#L21). These are recorded counters, without fresh tokenization or a live execution audit.

| Role | Local calls or batches | Cache hits | Input | Output | Total text tokens |
|---|---:|---:|---:|---:|---:|
| Qwen3 4B experiment designer | 87 | 34 | 21,095 | 2,107 | 23,202 |
| Same model, creative reviewer | 87 | 34 | 23,464 | 1,161 | 24,625 |
| Same model, cue extractor | 26 | 0 | 2,678 | 162 | 2,840 |
| Same model, art director | 1 | 0 | 271 | 13 | 284 |
| **Qwen subtotal** | **201** | **68** | **47,508** | **3,443** | **50,951** |
| SigLIP matching | 11 | — | 366 | 0 | 366 |
| Apple Vision, 305 each for text, classification and faces | 915 | — | n/a | n/a | n/a |
| **Overall** | **1,127** | **68** | **47,874** | **3,443** | **51,317** |

Across 500 requests that is 102.63 text tokens and 0.402 live language calls per request. Estimated metered cost was $0 overall and per request. The fresh replay used 269 recorded language responses and zero live calls. Its generated usage intro still says “Local inference on Apple silicon” because [reports.py line 44](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/reports.py#L44) is unconditional. This minor diagnostic wording could be tested by requiring “recorded observations” for replay while preserving the original live report.

- **Perception accounting.** 55 stills and 250 video frames across 79 paths imply 305 Vision handler calls, each with three requests in [inspect_media.swift](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/inspect_media.swift#L48). Those request counts are derived, without a separate event log. Of 258 scheduled video timestamps, eight fell beyond four roughly six-second clips at 7.5 and 9.5 seconds, verified with ffprobe. They are extraction attempts, with no frame for Vision. [SigLIP](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/scenes.py#L60) covered 65 distinct visual inputs in 11 batches, repeated across 1,040 trace entries. All 65 observation hashes and revisions matched. Text counts exclude padding, pixel tensors and Vision work. OCR confidence, individual label confidence after filtering, calibrated scene confidence, elapsed time, energy and hardware costs are absent. No missing billable calls were evident.
- **Acceptance.** Across 122 requests with language events, 20/26 cues and the one headline survived. Of 121 designer drafts, 68 appeared as hypotheses and 53 did not. Reviewer votes were 111 KEEP and 10 REJECT. Python discarded 43 KEEP drafts. Local pairs yielded 47 retained and 40 dropped, cached pairs 21 and 13. [commission](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/design.py#L199) stores final acceptance on the last call. The reviewer’s acceptance flag includes downstream filters. [LocalStudio.draft](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/specialists.py#L89) records no calibrated confidence or specific filter rejection reason.

### What reached clients

I reran [main.analyze](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/main.py#L74) on fresh in-memory copies of all 500 source pairs per condition, with recorded vision fixed. All three variants passed 500/500. **Zero allocations, balances, decision metrics, rationales, citations, completed comparisons, feasibility results or switching rules changed.** Language runs after allocation. Visual observations can affect eligibility before allocation.

| Intervention | Changed plans | Fields affected |
|---|---:|---|
| Suppress drafts, retain cue extraction | 69 | 68 hypotheses disappeared. Case 275's Kangoo route headline reverted to “How would this fit your workday?” |
| Disable all language roles | 76 | Same changes plus 20 less specific test arms and creative instructions, overlapping 13 hypothesis changes |
| Treat every review as KEEP, retain all other filters | 6 | Hypotheses added in 138, 246, 388, 402, 404 and 627, representing five distinct drafts |

**Accepted, current wording issue · medium.** In case 454 the cue “light silver device hero” came from signed limits 909–910 dated November 5. The original image (local `dataset/media/apple/iphone-trade-in-1446205074020714.jpg`) supports that finish. For the November 6 cutoff, delivery_2263, outcome-report_5265 and secondary-report_2288 give $703.52 / 100 estimates and 32/536 invalid (5.97%, below 8%). The $155 booking on ad_215 is supported. The designer's “a popular, eligible model” survived KEEP and [draft_supported](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/content.py#L43) into the CSV's proposed hypothesis. Neither the brief (local `dataset/campaign_briefs/apple.md`), approval nor estimate counts establish popularity or trade-in eligibility of the pictured phone. The predicted response may be conditional while its premise still needs evidence. **Smallest test** — require support for product attributes or omit the optional hypothesis. The original should lose the unsupported premise. This control already passed unchanged checks — “Increasing contrast around the silver phone may make the device easier to notice before shoppers check their own model and condition.” Only client wording would change.

**Rejected.** In 402 the designer predicted that showing retailer availability first could help recognition. The reviewer objected that cue order would not change retailer availability, a different claim. The final plan kept the two-scene swap, omitted the hypothesis, and booked $52 on ad_67 and $83 on ad_68 with $10 held. Bypassing critique restored only the prediction. The case illustrates a questionable rejection, without proving that the prediction would improve orders.

**Verdict on another model role.** Additional inference has not earned its cost on this evidence. The current reviewer uses 48% of text tokens and the same weights as the designer, as [ADR 0003](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/docs/adr/0003-reasoning.md) acknowledges. Its six marginal decisions give no measured quality gain and it retained the unsupported premise in 454. Use 402 and 454 to calibrate judges with the source of each draft hidden. Then randomize presentation of matched versions with filters alone, current review and a candidate reviewer on held-out campaigns, grouping reused prompts together. Have independent judges score unsupported claims, treatment fidelity and actionable specificity against the sources. Keep a new role only for a reproducible paired improvement with no added booking errors, reporting uncertainty, tokens and latency per material correction.

### Reproduction boundary

From the private checkout I ran the following controls. All changed inputs and run directories were temporary. No live inference, model download, upload, staging or full mutation suite was performed.

```sh
git rev-parse HEAD
shasum -a 256 runs/output.csv
.venv/bin/python -B code/evaluation/main.py runs/evaluation/scored_traces.jsonl --dataset dataset
scratch=$(mktemp -d)
.venv/bin/python -B code/main.py --scored --dataset dataset --replay runs/evaluation/scored_traces.jsonl --run-dir "$scratch/replay"
cmp runs/output.csv "$scratch/replay/output.csv"
```
