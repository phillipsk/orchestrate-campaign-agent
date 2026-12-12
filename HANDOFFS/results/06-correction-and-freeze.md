# Correction and freeze record · December 12, 2026 ET

**Decision · accept the private engineering candidate.** The [synthesis](05-synthesis.md) identified real defects in proposed tests and client-facing wording, plus failures on deliberately altered copies. We corrected those issues. The original purchases held up. The new plans differ on 30 requests, with **zero changes to placements, allocated amounts, balances or decision metrics**. The official checkout and submission status remain unchanged.

| Checkpoint | Identifier |
| --- | --- |
| Official input revision | `44cc3a7d4938176de59dc28420d9ce95839f380a` |
| Prior private review | `ae331b20e26704ad9bc2849c095db4c339769db6` |
| Prior CSV SHA-256 | `5b8d3bd4ce39b003d8f8cdd69b6c0071925731dde33b15bdeb2926d89c2f06e8` |
| Accepted implementation | `cffa79f70a42a4644d9c67c5f1cb953d9166857c` |
| Accepted CSV SHA-256 | `28e5dae7fabc4dd5bf6e1c29801dba79c82c9577be60be2b58198dfd567f2430` |
| Tested local code archive SHA-256 | `11cae33f261325b7acccd1777fe312d78f15b71403f5d9bc75a586d7970629a9` |

The archive includes the updated README, methods and generated verification material. Its hash identifies this particular local package. The CSV digest is the output comparison target. Reports 01–05 continue to describe the earlier run.

## What changed and how to check it

| Finding | Implementation and paired evidence |
| --- | --- |
| Client objective and proposed test | [Design](../../code/design.py) and [content checks](../../code/evaluation/content.py) retain CHAGEE’s campaign rule for both drinks. Cases 122 and 446 additionally require a fulfilled paid order containing oolong, counted once by order ID in each randomized arm, even for a mixed order. Without SKU data the product question stays open. The $54 test fits in 446 and exceeds the balance by $17 in 122. |
| Contradictory controls | DailyObjects 374 and 598 now compare a prepared colour-first A against model-first B. Both use identical cues and terms. In all twelve ordering proposals, the reason and the two prepared arms agree. Production cost and approval still need confirmation. [Proposal controls](../../tests/test_proposal_review.py) reject a claim that A is the unchanged live ad. |
| Unsupported claims and quotes | [Draft screening](../../code/specialists.py) withholds ungrounded social proof and product eligibility. Apple 93 and 454 lose the optional hypotheses while retaining the tests. Cases 127 and 216 keep the complete quoted labels. A conditional mechanism without the unsupported premise still passes. |
| Attribution, dollars and sources | [Claim checks](../../code/evaluation/claims.py), [comparison checks](../../code/evaluation/comparisons.py) and [source checks](../../code/evaluation/sources.py) reconstruct the evidence behind a finding and booking. [Controls](../../tests/test_claim_review.py) challenge 91 synchronized count swaps, all 414 individual active-limit omissions across 248 requests and all 96 groups of unfunded comparison reports. Case 640 still isolates a caption change. In 641 the button changed too. In 219 possible overlap keeps the cohorts separate. |
| Contract wording | [Dated terms](../../code/evidence.py) and [decision checks](../../code/evaluation/decision.py) enforce a per-market ceiling in 442, the revised shared cap in 523 and the absence of a certified bound in the negated 642 fixture. In the altered copies, the 442 bundle retains $20, the revised ceiling in 523 leaves $15, and 642 falls back to the confirmed option. These are sensitivity tests on changed terms. |
| Trial authority and economics | [Trial pricing](../../code/trials.py) and [commercial controls](../../tests/test_commercial_review.py) preserve the $6 fee when the label moves in 121. A signature alone cannot start 426. Reject an incorrect price component, falsely feasible quote, invented deadline or signed reference and a reversed switch objective in all 119 cost and two volume proposals. |
| Creative clearance | [Placement](../../code/placement.py) requires the scheduled preview and the checklist in 326, a multicolour first card and later in-hand detail in 303, and the approved script in the offer in 388 and 455. Keep 599 and 188 as controls. [Scene scoring](../../code/scenes.py) and [frame selection](../../code/creative.py) distinguish a rider holding the product from the pack in 86. [Asset controls](../../tests/test_asset_review.py) test a missed rider, a spurious face, both errors together, missing context and a weak direct score despite an irrelevant electronics tag. The genuine 1.0-second hold with 0.5-second context still clears $160. |
| Complete evaluation and replay | [Run checks](../../code/trace_integrity.py) reject a missing request, duplicate IDs and conflicting reuse of a prompt or frame. Conflicts fail in either order. An intentional scoped audit uses `--subset`. A replay reports zero live calls. [Integrity controls](../../tests/test_replay_integrity.py) preserve legitimate cache hits. |

## What a customer would actually see

The [creative audit](02-blind-creative.md#would-customers-see-a-different-test) found that an inserted line break could change nothing or hide a condition. I repeated its greedy word wrap with the exact approved English and Telugu captions, Pillow with RAQM, Helvetica Regular and Kohinoor Telugu Regular. This is a simulation. The feed renderer and production previews were unavailable.

| Width and font size in pixels | English 388, lines A → B | Telugu 455, lines A → B | Decision for a three-line preview |
| --- | --- | --- | --- |
| 240, 24 | 6 → 6 | 5 → 5 | Identical wrapping. Exclude. |
| 288, 16 | 3 → 4 | 3 → 4 | Both treatments risk hiding the delivery condition. Exclude. |
| 320, 16 | 3 → 4 | 3 → 3 | Only the Telugu example retains the full offer in this simulation. |
| 360 or 390, 16 | 3 → 3 | 2 → 3 | Both change wrapping with the complete text visible. Verify in the placement. |
| 430, 16 | 2 → 3 | 2 → 3 | Same qualification as 360. |

Require visibly different wrapping and the full offer in both arms before launch. For 394 change only the background behind the pickup-time selector by one exposure step. Keep the selector pixels, choices, timing, audio and animation. Compare the actual served window before release. No alternate production creative was generated. All three plans have zero remaining rollout balance. None claims lift or commits test spend.

## Check the value of model critique

The [tool audit](04-replay-and-tools.md#what-reached-clients) identified six hypotheses restored by bypassing the baseline reviewer. A separate reviewer received the brief, evidence excerpt, customer question and identical experiment with either the draft or no addendum. Presentation labels were shuffled. The reviewer had no source code, prior decisions or critique history.

| Baseline pair | Preferred | Reason |
| --- | --- | --- |
| 138 | Omit | Assumes a later promotional sequence and predicts faster decisions without a clear link to eligible claims. |
| 246 | Omit | Reading a discussion shot as an approval signal confuses approval with submitting a review. |
| 388 | Tie | The pause is plausible. Faster engagement adds little to the delivered-order decision. |
| 402 and 404 | Include, slight preference | Leading with retailer availability could answer where to buy. Faster recognition remains unmeasured. This is one reused draft. |
| 627 | Omit | The evidence excerpt did not establish that the emphasized detail was the workflow instruction. |

On five distinct drafts the reviewer favored omission three times, inclusion once and tied once. This selected sample and single judge cannot establish a general effect. Retain the critique for viable drafts, screen unsupported claims first and add no new runtime model. The behavior of shared weights can be correlated. See [ADR 0004](../../docs/adr/0004-run-integrity.md).

## Verification and costs

The control CSV first reproduced exactly from its recorded observations. Regression fixtures demonstrated failures before the fixes. A live pilot passed all 500 plans. A further negative control exposed a weak actor score that could borrow an unrelated label. After tightening that check, the second live run reproduced the pilot CSV and usage totals. Both sets of decoded trace records were equal. Raw JSON key ordering varied across runs.

| Check | Observed |
| --- | --- |
| Scored decisions | 500/500 passed. 351 fully allocated, 145 partly held and four fully held. Each balance reconciled separately. |
| Worked examples | 37/37 passed the source and worked-field checks. |
| Separate arithmetic | 478 divisible decisions matched the independent optimum given the same eligibility. All 22 discrete ledgers balanced and the evaluator checked the menus. The sample solver also passed 37/37. |
| Unit and adverse tests | 69 passing tests. [Mutation suite](../../tests/check_evaluator.py) rejected 8,963/8,963 altered copies across 61 categories with 500 valid controls. The targeted suites and mutation counts overlap. |
| Experiments | 96 completed comparisons and 121 future tests. Twelve of 20 quotes fit. Three of six signed schedules clear balance, inventory and timing. A feasible slot may still be underpowered. |
| Extracted archive | 40 entries. Archive integrity and README links checked. Standard-library replay produced identical CSV bytes in forward and reverse trace order. The extracted audit, budget checks, unit suite and mutations passed. |
| Live run from the extracted archive | A third full run on this Mac passed all 500 checks at the request level. CSV and usage report matched byte for byte. All 500 decoded records matched the final private run. |
| Local environment | Python dependencies passed `pip check`. Dashboard JavaScript passed `node --check`. Private engineering reports, original inputs and the development log remain outside the archive. |

Across the 30 changed plans, 28 comparison arrays, 20 creative recommendation arrays, ten citation arrays and one rationale changed. These groups overlap. The reason for declining the English offer in 455 now explicitly names the Telugu requirement. New observations also changed evidence detail for 71, 86, 101, 249, 303, 379, 391, 435 and 612. The creative hypotheses for 391, 394 and 435 changed after their evidence or treatment changed. All 20 peer uses remain descriptive or inspirational.

| Metered activity | Prior | Accepted |
| --- | ---: | ---: |
| Distinct visual inputs | 305 | 317 |
| Vision requests, three per input | 915 | 951 |
| SigLIP batches | 11 | 11 |
| Local Qwen calls | 201 | 163 |
| Of those, creative reviewer calls | 87 | 50 |
| Cached language responses | 68 | 56 |
| Reviewer tokens | 24,625 | 13,858 |
| All measured text tokens | 51,317 | 40,467 |
| Text tokens per request | 102.63 | 80.93 |
| Estimated metered inference charges | $0 | $0 |

The 10,850-token reduction is 21.1%. Twelve additional visual observations cost 36 Vision requests. There were 37,521 input and 2,946 output tokens. Across 121 designs, 72 reached the review prompt including reuse and 66 retained a hypothesis. Nineteen of 25 extracted cues passed the span checks. Hardware, electricity and development conversations are outside this accounting.

## Limits, rollback and next decision

The [prior systems research](01-prior-submissions.md) informed tool accounting and the requirement for evidence behind claims. Other editions supply no December judging weights. The [commercial sensitivity check](03-commercial-terms.md#policy-sensitivity) found seven Amul reservations conditional on address confirmation. No new unconditional release rule was supplied. Preserve those conditions and the existing full hold on locked artwork in 639. Historical efficiency can change with spend. Script and scene evidence remain heuristic. Source checks share some parsing and rendering with the planner. These tests establish local behavior on specific inputs.

To reproduce, follow the [README](../../README.md#reproduce-the-csv) and [review procedure](../06-correction-and-freeze.md). For rollback, preserve the candidate, use the earlier `ae331b2` source with its matching control observations in an isolated checkout and verify the prior CSV digest above. The control artifacts are kept locally. A new clone requires the original dataset and either the matching traces or fresh inference. Never hand-edit a generated CSV.

Reopen this candidate for a demonstrated decision error, a changed requirement or a measured improvement with the same controls. Further unrestricted review rounds have a lower priority than preserving a reproducible candidate.
