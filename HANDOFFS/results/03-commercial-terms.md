# Client budget and trial feasibility audit

**Complete · 12 December 2026 · Track 03**
Solution `orchestrate-campaign-agent` at `ae331b20e26704ad9bc2849c095db4c339769db6` on main. Verified `runs/output.csv` SHA-256 `5b8d3bd4ce39b003d8f8cdd69b6c0071925731dde33b15bdeb2926d89c2f06e8`. Contract and inputs from `hackerrank-orchestrate-december26` on solution at `44cc3a7d4938176de59dc28420d9ce95839f380a`. The official root CSV and archive are outside this audit.

Scope covers the synthetic buyer decisions, limits, projected contribution, test quotes, readout feasibility and their evaluator checks. Each request stands alone. No new inference or submission. The review used recorded creative permissions and constant marginal yields for divisible media. No work within the agreed scope remains.

**Record key**
S denotes scope, A ad, D delivery, O outcome report, G secondary report and L ad limit. Numbers are the numeric suffixes of the original IDs. CPO is cost per qualifying outcome. All prices are USD.

[Findings](#buyer-decision) · [Reconciliation](#what-reconciled) · [Test quotes](#every-test-quote) · [Blind decisions](#blind-decisions)

## Buyer decision

**Keep the current rollout amounts under the recorded creative approvals. Fix the switching-rule check before trusting the evaluator to review a revised test.** A one-word edit reversed the objective in each of 121 proposed tests. All 121 altered plans still passed all 21 evaluator checks, including every priced test. The saved proposals point in the correct direction.

All 20 blind predictions matched ad, scope, spend and balance. All 500 plans reconciled. I found no better legal purchase under constant marginal yields and the stated menus. Twelve of 20 priced tests are affordable. Only six have signed schedules and only **50, 138 and 433** meet cost, inventory and readout simultaneously. Hold the experiments in 88, 426 and 459. Approval and adequate statistical power are separate decisions.

Two trial designs need clarification before launch. Both leave today’s rollout intact. The evaluator findings come from changes to copies of the output. A separate set of five risks appeared only after changing the source terms.

### Current proposals

**CHAGEE 446 and 122 | The reported outcome cannot isolate the requested oolong result.** The requests ask about a larger crop for oolong. The brief (local `dataset/campaign_briefs/chagee.md`) credits either featured drink. A102 offers both, although the image (local `dataset/media/chagee/tiramisu-teas-1-1714832280077078-01.jpg`) shows Da Hong Pao. O1607 and O1613 each report 21 fulfilled orders with no flavor split. In both saved comparisons, [design.commission](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/design.py#L259) switches on overall cost per fulfilled featured order with cancellations ≤8%. That is the correct campaign metric. It cannot establish an oolong lift by itself.

- As a counterexample, let equal $27 arms have 10 vs 12 fulfilled orders and zero cancellations. If oolong falls from 8 to 6, aggregate CPO improves from $2.70 to $2.25 while oolong CPO worsens from $3.375 to $4.50. A positive control with 8 to 10 oolong orders has the same aggregate result. These are illustrative counts, with no claim about statistical significance.
- Keep the official aggregate switch rule. Add an arm-level count of distinct paid, fulfilled order IDs containing oolong, with SKU captured before deduplication. Predefine how to handle mixed orders. If the split is unavailable, report the product question as unresolved. Add the two examples above to the proposal checks. In 446, $54 buys the quoted comparison exactly. In 122, even a correctly instrumented test needs another $17.

**DailyObjects 598 and 374 | Two instructions give the control different content.** In the ad catalog (local `dataset/ads.sqlite`), A33 says “Find the Stack Leatherette case for your phone model and pick the colour that suits you.” D774 and D777 use this ad. The creative recommendation says to use the existing execution as control. The proposal instead defines A as colour first and B as model first. Following the existing-control instruction literally risks testing model first against itself. [creative.propose_creative](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/creative.py#L262) writes the reason before [design.commission](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/design.py#L165) changes the order.

- Keep the explicit contrast and label A as a prepared, reversed-order version, B as model first. State that both use the same two cue lines, equal spend, audience, price, image and CTA. Retain the ≤10% return limit and compare cost per retained case. Confirm that the $16 setup covers the prepared versions before launch. The quoted minimum is $56, with $65 available in 598 and $37 in 374.
- Extend `tests/test_measurement.py::test_proposed_change_is_distinct_from_the_control` to compare the reason and both arms with the catalog sequence. The present test checks arm order only. As a positive control, Nike 121 uses current A92 with an existing second-sentence size cue and proposes moving that cue earlier.

### Evaluator weaknesses on altered copies of the output

**First priority — verify which result would cause a switch.** The [official comparison requirements](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/problem_statement.md#when-to-use-an-ab-comparison) require the result on both metrics that would change the plan. [proposed_tests](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/comparisons.py#L253) checks event and guardrail terms but omits the direction of the primary objective. In each fresh copy, change only `decision_rule` from “reduces cost” to “increases cost” (119 cases) or “increases qualifying outcomes” to “reduces qualifying outcomes” (131, 494). [evaluate](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/main.py#L40) accepted every reversal, including the 20 priced proposals. All unchanged controls passed. Replacing the whole rule with “Automatically switch.” failed in 153, 426 and 459, consistent with the existing deletion-style test.

Derive a required direction from the request objective, validate the complete switch clause against it and retain the settlement, limit and inconclusive-result conditions. Start with original versus one-word reversal in 153 and 131, then repeat across the 121. For a general language interface, use a structured criterion and check that the rendered instruction agrees.

**Second priority — validate trial fields as a coherent quote.** The JSON guide (local `dataset/output_json.md#comparisons_json`) permits a settlement flag only with a result deadline. Changing one field at a time, the full evaluator accepted an invented `fits_deadline=true` in **14/14** budget-only tests, a fictitious `quote_id` in **6/6** timed tests, and zeroed `setup_fee_usd` in **6/8** fee-bearing tests with totals untouched. In 153 it also accepted `feasible=true` alongside `fits_budget=false`. It correctly rejected a $0.01 total in **20/20**, a changed remaining amount in 523, a forced selection in 426 and forced feasibility in 459. In [validate_schedule and proposed_tests](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/comparisons.py#L201), bind the quote to the active limit ID, scope and base ad. Recalculate each component, disallow fabricated timing on a price-only quote, and reject feasibility if any required flag fails. The smallest regressions are 121 with a spurious date flag, 153 with zero fees and 426 pointing at provisional L24 instead of L25.

### Risks under changed terms

These are reproducible failures on in-memory copies only. For source edits I supplied the changed request or limit consistently to the planner and the evaluator's in-memory source index. I reused recorded creative evidence, rebuilt the financial decision and relevant comparison context with no model calls, and tested the altered terms against themselves. Each failure below passed all 21 checks. The matching original controls passed with the expected decisions. Each row gives a minimal regression and where to fix it.

| Source and one change | Observed exposure and correct action | Control and smallest repair |
|---|---|---|
| 442, replace the market sentence with “No funded market may exceed 12% uninstalls.” | S293 A13 $60 plus S294 A12 $60, left $0. It forecasts 20 orders at 4/40 overall but breaches Seattle at 3/20. Restore S293 A13 $42 and S294 A12 $58, left $20. This costs three projected orders and clears both 1/12 and 1/18, 2/30 together. | “Each funded market must keep uninstalls at or below 12%.” works. 293 legitimately buys both standalones. In `evidence.requirements` and `evaluation.decision.fixed_options`, recognize prohibitions and reject an unassigned market-rate clause. Test both phrasings against the same menu. |
| 523, change the last cap sentence to “As of 2026-11-16 this ceiling is $105.” | The parsers keep $128. S1439 A85 $70 plus S1440 A86 $50 exceeds the new ceiling by $15. Keep $70 and $35 with $15 left. Both failure rates still pass. The extra 15 × 210 / 591.40 ≈ 5.33 expected orders have no spending authority. | “Effective 2026-11-16 this ceiling is $105.” and reversing the two original dated sentences both work. In `evidence._shared_budget` and `evaluation.decision.shared_limit`, bind dated continuations to the group and stop on an unmatched revision. Assert $105 in each order. |
| 642, insert “never” before “confirmed” in the reconciler's one-error guarantee | S1462 A191 still gets $140 on an unsupported 2% upper bound. Without a certified maximum use S1462 A107 $140, A191 $0, left $0. G2493 is 1/101. The fallback yields about 17.39 fewer expected checkouts at the historical rates but satisfies the evidence rule. | Removing “at most one misroute” entirely sends the money to A107, as do a 99 denominator and missing G2494. In `evidence._routing_bound` and `evaluation.decision.secondary_result`, require affirmative, applicable evidence for the bound and reject negation or uncertainty. Pair “confirmed” with “never confirmed” in the same test. |
| 121, reorder “one-time $6 setup fee” to “$6 one-time setup fee” | Both readers charge $54 instead of $60, showing $8 spare rather than $2 at the original $62 balance. Holding available money fixed at $59.99, the same wording change flips a one-cent shortfall to a false pass. Rollout stays $52 California and $70 New York. | The original wording passes at $60 and fails at $59.99. In `trials.trial_price` and `evaluation.comparisons.test_cost`, associate the fee amount on either side of the fee label, count it once and flag unmatched fee words. Run the two word orders at each boundary. |
| 426 L25, replace the clearance sentence with “The contract was signed December 8. Start date awaits approval.” | The only calendar date is treated as a start and moved to the 12-09 cutoff. The plan selects the $46 slot and predicts 12-12. Without a signed start, defer and leave $46 available. The latest viable start would be 12-10 for the 12-13 readout. | Adding the same earlier signing date while preserving the 12-11 clearance correctly defers to a 12-14 result. Require a scheduling role even for one date in `trials.read_date` and `evaluation.comparisons.calendar_date`. Test a publication-only note against a separately dated launch. Preserve the quote while marking the start unconfirmed. |

### Policy sensitivity

Seven Amul rationales condition release on address confirmation (60, 94, 225, 333, 515, 595, 604). The recommendation is a reservation subject to confirmation. The brief (local `dataset/campaign_briefs/amul.md`) does not specify that all such reservations must be withheld. [creative.propose_creative](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/creative.py#L194) adds this warning after booking. I found no basis to import 639's production lock into all seven.

If the buyer requires unconditional release, case 94 illustrates the cost. Replace S692 A71 $150 with S690 A72 $150, left $0, only if the Nashik address cannot be cleared. D1371/O2887/G1440 supports 40 outcomes on $492.75 and 35/430 invalid codes, within 10%, with a $150 scope cap. D1373/O2891/G1442 supports 70 on the same spend and 60/765. Expected volume falls from 21.31 to 12.18, a loss of 9.13. The policy changes feasibility. There is no improvement on the original terms. As a narrow test, require a pre-booking clearance in a copy of 94 and check this fallback. Use 638's expressly authorized crop and 639's locked artwork as opposite controls.

## What reconciled

I compared every decoded CSV record with its `runs/scored.json` plan and every stored request with the original CSV (local `dataset/marketing_requests.csv`). The private dataset symlink resolves to the official dataset. The project record identifies `b21e158` as the accepted run checkpoint. The only change under `code/` through the reviewed HEAD is `methods.md`. I verified artifact identity by hash and input equality, without rerunning inference.

| Objective | Fully booked | Partly booked | Fully held | Cases |
|---|---:|---:|---:|---:|
| Lower CPO | 293 | 122 | 3 | 418 |
| More confirmed outcomes | 15 | 15 | 0 | 30 |
| Higher net value | 43 | 8 | 1 | 52 |
| Total decisions | 351 | 145 | 4 | 500 |

- **584 funded lines** across exactly 500 distinct requests. Every line was positive, unique by case, scope and ad, with at most two decimal places. Each request budget equals rollout plus nonnegative unallocated cents. I checked campaign ownership, dated deliveries, active limits, scope membership, guards, outcome minima and the recorded creative permissions. These are independent hypothetical decisions. No cross-client dollar sum is meaningful.
- **145 partial holds** split into 108 ordinary scope or placement ceilings, 17 zero-capacity cases with backup limits, nine binding shared caps below budget, ten whole blocks and one menu bundle. No idle amount could buy additional eligible volume under the stated constraints.
- **Four complete holds** are supported. In 429 neither first-attempt audit passes. In 470 L740 and L742 give 19 × ($5.85 − $0.60) − $135 = −$35.25 and 14 × ($7.10 − $0.60) − $135 = −$44 after O2452 revises 198 to 108. A better quote or contribution must yield positive net. In 513 L656/L659 require both matcha presentations, excluding the single oolong card. G2499 on the cleared ad gives 31/348, above 8%. A new approval or better settled cancellations would reopen it. In 639 the conflicting printed address cannot be cropped or replaced this flight. 638 shows what an explicit production permission changes.

### Independent calculation and limits of verification

I used read-only SQLite and the official request fields, without importing the planner or evaluator into the independent arithmetic. For each eligible client delivery I took the latest qualifying snapshot published by cutoff, respecting the signed series in 164 and 323. I grouped on scope and ad and compared summed spend, counts and guardrail components with the saved metrics. I ordered only published and effective limits by effective date then publication. The bound in 642 and 643 was calculated from the request and report denominator. I used recorded creative permissions as a separate input. This review does not independently certify perception across the archive.

For the divisible cases, every shared ceiling in the inputs covers all candidate ads in that request. I checked that membership and reduced it to a budget constraint. Within each scope, I kept the highest-yield legal spend segments up to the scope ceiling, then merged across scopes using exact rational yields and integer cents. Under constant returns an exchange of a lower-yield cent for an available higher-yield cent increases the objective. That argument would need revisiting for intersecting group and scope caps or saturation. The six product-specific contribution requests that say “one more block” also put the whole budget on one ad. No proration is needed for those choices.

For 20 exclusive reservations I enumerated skip and both complete offers, floored projected outcomes, and required strictly positive net for economic bookings. For the two fixed menus I independently checked all five possibilities in the blind analysis. No superior eligible option appeared.

Only after the source-first calculation did I run [review/check_budgets.py](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/review/check_budgets.py) on the recorded JSON. It reported **478 divisible, 22 discrete, 0 failed**. It checks the ledger on all rows, then skips discrete optimization. For at most six divisible candidates it compares the plan to vertices of a continuous linear relaxation using exact fractions. It reuses the evaluator's source reader, metric and shared-cap logic, and the trace's creative permissions. Its result tests allocation given those inputs. Correlated interpretation errors, trial design and actual incremental response are outside that check.

<details>
<summary>Independent whole-reservation calculations for all 20 cases</summary>

Each cell gives ad, signed limit, price and floored outcomes. Net values include incentives and media. Both historical guardrails pass in each row. Holding earns zero.

| Case | Offer 1 | Offer 2 | Buy | Left |
|---|---|---|---|---:|
| 54 | A41 L713 $150 → 11 | A42 L715 $71 → 7 | A41 | 10 |
| 59 | A101 L737 $135 → 21, net +46.65 | A102 L739 $135 → 28, net +26.00 | A101 | 0 |
| 63 | A28 L707 $131 → 15 | A29 L709 $62 → 9 | A28 | 14 |
| 145 | A92 L749 $125 → 18, net +343.00 | A93 L751 $125 → 24, net +259.00 | A92 | 0 |
| 197 | A75 L725 $69 → 20 | A76 L727 $142 → 32 | A76 | 13 |
| 245 | A33 L743 $150 → 20, net +45.00 | A34 L745 $150 → 24, net +9.60 | A33 | 0 |
| 247 | A131 L731 $53 → 12 | A132 L733 $107 → 17 | A132 | 13 |
| 282 | A33 L746 $150 → 32, net +21.20 | A34 L748 $150 → 25, net +68.75 | A34 | 0 |
| 291 | A127 L761 $160 → 46, net +49.30 | A128 L763 $160 → 36, net +88.40 | A128 | 0 |
| 307 | A41 L716 $75 → 13 | A42 L718 $151 → 18 | A42 | 9 |
| 308 | A131 L734 $112 → 12 | A132 L736 $55 → 8 | A131 | 8 |
| 343 | A81 L755 $160 → 41, net +57.30 | A82 L757 $160 → 29, net +89.40 | A82 | 0 |
| 346 | A92 L752 $125 → 28, net +289.40 | A93 L754 $125 → 21, net +396.85 | A93 | 0 |
| 440 | A28 L710 $65 → 12 | A29 L712 $138 → 19 | A29 | 7 |
| 470 | A101 L740 $135 → 19, net -35.25 | A102 L742 $135 → 14, net -44.00 | Hold | 135 |
| 477 | A12 L719 $116 → 18 | A13 L721 $57 → 12 | A12 | 14 |
| 518 | A127 L764 $160 → 31, net +70.95 | A128 L766 $160 → 39, net +50.60 | A127 | 0 |
| 520 | A12 L722 $60 → 8 | A13 L724 $123 → 13 | A13 | 7 |
| 586 | A75 L728 $139 → 29 | A76 L730 $73 → 19 | A75 | 16 |
| 626 | A81 L758 $160 → 26, net +109.10 | A82 L760 $160 → 34, net +27.00 | A81 | 0 |

</details>

### Every test quote

All **121** proposals reported the exact post-rollout balance, including the 101 without a price. I found 14 direct media quotes in the requests and six timed quotes in the active signed notes. For each I checked the eligible base and scope, the market or signed ad, disjoint equal arms, relevant client testing allowance, and the original pricing terms. A direct quote supports an affordability decision only. All quoted amounts fit the corresponding campaign testing ceiling before any unreported prior draw. None is deducted from rollout.

L identifies the binding rollout note on the test placement. For direct quotes the case request supplies the separate test price. USD gap is the surplus or shortfall against the illustrated quote. In 459 the displayed $22 option is infeasible and no slot is selected.

| Case | Note · test scope and ad | Remaining after rollout | Price basis | Quote | Gap | Outcome |
|---|---|---|---|---:|---:|---|
| 50 | L10 · S287 A01 | 166 − 47 − 68 = 51 | 2 × 22 + 6 | 50 | +1 | Fits |
| 88 | L13 · S289 A01 | 166 − 81 − 68 = 17 | 2 × 22 + 6 | 50 | -33 | Defer |
| 91 | L49 · S313 A58 | 174 − 83 − 64 = 27 | 2 × 24 + 0 | 48 | -21 | Short |
| 113 | L46 · S311 A58 | 174 − 45 − 64 = 65 | 2 × 24 + 0 | 48 | +17 | Affordable |
| 121 | L58 · S319 A92 | 184 − 52 − 70 = 62 | 2 × 27 + 6 | 60 | +2 | Affordable |
| 122 | L67 · S325 A102 | 176 − 68 − 71 = 37 | 2 × 27 + 0 | 54 | -17 | Short |
| 138 | L22 · S295 A21 | 181 − 58 − 77 = 46 | 2 × 23 | 46 | +0 | Fits |
| 153 | L43 · S309 A54 | 196 − 80 − 73 = 43 | 2 × 24 + 12 | 60 | -17 | Short |
| 182 | L40 · S307 A54 | 196 − 60 − 73 = 63 | 2 × 24 + 12 | 60 | +3 | Affordable |
| 233 | L31 · S301 A28 | 215 − 96 − 75 = 44 | 2 × 32 + 0 | 64 | -20 | Short |
| 352 | L28 · S299 A28 | 215 − 69 − 75 = 71 | 2 × 32 + 0 | 64 | +7 | Affordable |
| 374 | L37 · S305 A33 | 207 − 88 − 82 = 37 | 2 × 20 + 16 | 56 | -19 | Short |
| 414 | L61 · S321 A92 | 184 − 73 − 70 = 41 | 2 × 27 + 6 | 60 | -19 | Short |
| 426 | L25 · S297 A21 | 181 − 58 − 77 = 46 | 2 × 23 | 46 | +0 | Defer |
| 433 | L698 · S253 A24 | 140 − 110 = 30 | 28 or 22 total | 22 | +8 | Fits |
| 446 | L64 · S323 A102 | 176 − 51 − 71 = 54 | 2 × 27 + 0 | 54 | +0 | Affordable |
| 459 | L701 · S1306 A24 | 140 − 110 = 30 | 28 or 22 total | 22 | +8 | Defer |
| 490 | L55 · S317 A75 | 204 − 85 − 78 = 41 | 2 × 28 + 0 | 56 | -15 | Short |
| 592 | L52 · S315 A75 | 204 − 69 − 78 = 57 | 2 × 28 + 0 | 56 | +1 | Affordable |
| 598 | L34 · S303 A33 | 207 − 60 − 82 = 65 | 2 × 20 + 16 | 56 | +9 | Affordable |

### Signed calendars and power

Dates below are in 2026. The day of launch is day zero. Arms run in parallel. Add ceiling(required ÷ daily) and the full review lag to the signed start. The calendar result assumes full enrollment. This is why 459 can show a calendar pass and an inventory failure at the same time.

| Cases · option | Need / eligible / daily per arm | Start + delivery + review | Earliest result / required | Operational decision |
|---|---|---|---|---|
| 50, 88 · New York | 15 / 34 / 18 | Jan 28 + 1 + 2 | Jan 31 / Jan 31 | 50 fits. 88 is $33 short. |
| 138 · London | 19 / 24 / 21 | Dec 10 + 1 + 2 | Dec 13 / Dec 13 | Fits exactly. |
| 426 · London | 19 / 24 / 21 | Dec 11 + 1 + 2 | Dec 14 / Dec 13 | One day late. |
| 433, 459 · Standard | 24 / 30 / 12 | Feb 22 + 2 + 2 | Feb 26 / Feb 25 | $28 fits with $2 spare. One day late. |
| 433 · Accelerated | 16 / 17 / 16 | Feb 22 + 1 + 2 | Feb 25 / Feb 25 | Largest feasible slot, 16 per arm. |
| 459 · Accelerated | 16 / 13 / 16 | Feb 22 + 1 + 2 | Feb 25 conditional / Feb 25 | Only 13 per arm. Defer both offers. |

The signed rates permit an operational pilot. They do not establish the power to detect a useful change. Under the [documented illustration](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/methods.md#price-the-trial-and-ask-what-it-could-teach), 280/√(2n) gives about 51.1, 45.4, 40.4 and 49.5 percentage points at 15, 19, 24 and 16 people per arm respectively. This assumes independent binary outcomes, 50% baseline, two-sided 5% significance and 80% power under a normal approximation. It is especially rough at these sizes. The actual CPO and failure-rate denominators require their own baselines, uncertainty criteria and sample plan. The 14 direct quotes have no authorized timing or sample guarantee.

### Boundary checks that held

- In 197, $142 buys A76 for 32 projected outcomes. At $141.99, A75 costs $69 for 20 and leaves $72.99. For D2447, changing remaining unit capacity alone to 0, 1, 2 or 3 gives $0, $2.19, $4.38 or $6.57 at the observed yield.
- In 153 the Northeast cap before, on and after the Jan 12 revision is $90, $80 and $80. In 523 the joint ceiling for Nov 15–17 is $128, $105, $105. In 293 the June 3 revision cuts the Seattle limit to $57, making the bundle preferable on June 3 and 4. These date shifts are sensitivity checks, never historical inputs to the original answer.
- In 43, moving from Mar 23 to 24 admits O1643 and changes $80 on A42 to $160 on A41. In 87 even a hypothetical June 5 cutoff leaves O1738 pending until O1739 is published June 7. The delayed report cannot justify the original booking.
- In 138 the $46 test fits at equality and fails at $45.99. In 433 changing only the expedited roster from 17 to 16 still works. At 15 it fails. Extending readout to Feb 26 selects the 24-person Standard slot in both 433 and 459. In 426 an unrelated earlier date in the question or note leaves the explicit signed schedule intact.
- Both focused suites passed locally, seven tests in `tests/test_contracts.py` and ten in `tests/test_measurement.py`. I also inspected the altered-output controls in `tests/check_evaluator.py` and the relevant clearance and claims tests. All custom probes used in-memory copies and `.venv/bin/python -B`.

## Blind decisions

Recorded before looking at the solution, generated plans, tests or prior commentary. Amounts are USD. The first date is the information cutoff and the second the decision deadline. Dates are in 2026 unless labeled. The signed menu or rule in the corresponding marketing request is also a source.

| Case | Cutoff / decision | Goal | Protected rate | Budget | Expected rollout | Left |
|---|---|---|---|---:|---|---:|
| 523 | 11-17 / 11-20 | CPO | first order delivery failure rate <= 10% | 120 | S1439 A85 $70, S1440 A86 $35 | 15 |
| 293 | 06-02 / 06-04 | Volume | seven day uninstall rate <= 10% | 120 | S291 A13 $60, S292 A12 $60 | 0 |
| 442 | 06-02 / 06-04 | Volume | seven day uninstall rate <= 10% | 120 | S293 A13 $42, S294 A12 $58 | 20 |
| 197 | 04-24 / 04-28 | Volume | dealer no show rate <= 18% | 155 | S417 A76 $142 | 13 |
| 245 | 05-15 / 05-17 | Net | eligible case return rate <= 10% | 150 | S449 A33 $150 | 0 |
| 282 | 05-15 / 05-17 | Net | eligible case return rate <= 10% | 150 | S471 A34 $150 | 0 |
| 492 | 06-18 / 06-21 | Net | coastal collection return rate <= 8% | 155 | S967 A124 $77 | 78 |
| 153 | 01-13 / 01-17 | CPO | qualified demo no show rate <= 20% | 196 | S309 A54 $80, S310 A55 $73 | 43 |
| 182 | 01-13 / 01-17 | CPO | qualified demo no show rate <= 20% | 196 | S307 A54 $60, S308 A55 $73 | 63 |
| 138 | 12-09 / 12-11 | CPO | rejected eligible area claim rate <= 8% | 181 | S295 A21 $58, S296 A23 $77 | 46 |
| 426 | 12-09 / 12-11 | CPO | rejected eligible area claim rate <= 8% | 181 | S297 A21 $58, S298 A23 $77 | 46 |
| 433 | 02-22 / 02-25 | CPO | failed guide delivery rate <= 8% | 140 | S253 A24 $110 | 30 |
| 459 | 02-22 / 02-25 | CPO | failed guide delivery rate <= 8% | 140 | S1306 A24 $110 | 30 |
| 642 | 10-24 / 10-27 | CPO | live mode misrouting rate <= 2% | 140 | S1462 A191 $140 | 0 |
| 643 | 10-24 / 10-27 | CPO | live mode misrouting rate <= 2% | 140 | S1464 A107 $140 | 0 |
| 429 | 10-23 / 10-26 | CPO | first attempt assigned test link share >= 94% | 140 | Hold all | 140 |
| 87 | 06-02 / 06-04 | CPO | seven day uninstall rate <= 10% | 130 | S360 A12 $65 | 65 |
| 109 | 04-07 / 04-10 | CPO | two channel publication failure rate <= 12% | 135 | S366 A61 $67 | 68 |
| 161 | 09-26 / 09-29 | CPO | eligible air monarch iv return rate <= 10% | 125 | S208 A92 $125 | 0 |
| 189 | 11-13 / 11-16 | CPO | correct practice org share of workflow starts >= 82% | 130 | S415 A139 $130 | 0 |

<details>
<summary>Source ledger for the blind decisions, including displaced reports and later revisions</summary>

All rows here are in eligible scopes. A dash means no explicit ceiling or no applicable record. It does not signify zero capacity. Each rate is a count over the audited denominator. Delivery dates precede the publication dates shown after @. An arrow marks scheduled settlement of a pending report. Dates on limits are publication / effective. Rows after the cutoff are labeled late, and a later effective date prevents use even if already published. Final reports are observed on publication unless superseded. The booking and trial forecasts below are separate.

| Case | Scope (cap) / ad | Delivery @ date / spend | O count @ publication | G counts @ publication (days) | L dollars @ published / effective and unit capacity |
|---|---|---|---|---|---|
| 523 | S1439 (120.0) A85 | D2447 @03-26 / 591.40 | O5130 270 @03-31 | G2458 140/1757 @03-31 (3) | L601 82 @11-10/11-10, L602 70 @11-16/11-16, L604 120 @11-17/11-21 |
| 523 | S1440 (120.0) A86 | D2448 @03-26 / 591.40 | O5132 210 @03-31 | G2459 60/770 @04-01 (3) | L603 50 @11-16/11-16 |
| 293 | S291 (80.0) A12 | D758 @05-22 / 105.00 | O1515 30 @05-26 | G827 7/58 @05-29 (7) | – |
| 293 | S291 (80.0) A13 | D756 @05-22 / 105.00 | O1511 23 @05-26 | G825 4/50 @05-29 (7) | L15 72 @05-28/05-28, L16 62 @06-01/06-01, L17 57 @06-03 late/06-03 |
| 293 | S292 (64.0) A12 | D757 @05-22 / 105.00 | O1513 18 @05-26 | G826 4/48 @05-29 (7) | – |
| 442 | S293 (80.0) A12 | D761 @05-22 / 105.00 | O1521 30 @05-26 | G830 7/58 @05-29 (7) | – |
| 442 | S293 (80.0) A13 | D759 @05-22 / 105.00 | O1517 23 @05-26 | G828 4/50 @05-29 (7) | L18 72 @05-28/05-28, L19 62 @06-01/06-01, L20 57 @06-03 late/06-03 |
| 442 | S294 (64.0) A12 | D760 @05-22 / 105.00 | O1519 18 @05-26 | G829 4/48 @05-29 (7) | – |
| 197 | S417 (–) A75 | D949 @04-09 / 432.60 | O1938 130 @04-19, O1941 80 @04-25 late | G1018 39/249 @04-16 (3) | L726 75 @04-21/04-21, L725 69 @04-23/04-23 |
| 197 | S417 (–) A76 | D950 @04-09 / 432.60 | O1940 100 @04-19 | G1019 30/196 @04-16 (3) | L727 142 @04-23/04-23 |
| 245 | S449 (150.0) A33 | D997 @2025-11-07 / 661.25 | O2049 140 @2025-11-14, O2052 90 @2025-11-17 | G1066 36/472 @2025-11-16 (7) | L743 150 @05-14/05-14, L744 150 @05-16 late/05-16 |
| 245 | S449 (150.0) A34 | D998 @2025-11-07 / 661.25 | O2051 110 @2025-11-14 | G1067 25/345 @2025-11-14 (7) | L745 150 @05-14/05-14 |
| 282 | S471 (150.0) A33 | D1031 @05-04 / 904.12 | O2130 196 @05-11, O2133 126 @05-16 late | G1100 63/826 @05-13 (7) | L746 150 @05-14/05-14, L747 150 @05-16 late/05-16 |
| 282 | S471 (150.0) A34 | D1032 @05-04 / 904.12 | O2132 154 @05-11 | G1101 35/483 @05-14 (7) | L748 150 @05-14/05-14 |
| 492 | S966 (155.0) A123 | D1787 @06-06 / 943.32 | O3754 276 @06-14 | G1856 24/504 @06-14 (7) | L386 155 @06-12/06-12, L387 0 @06-17/06-17 units 0, L388 155 @06-18/06-22 |
| 492 | S967 (125.0) A124 | D1788 @06-06 / 943.32 | O3756 204 @06-14 | G1857 12/276 @06-14 (7) | L389 77 @06-17/06-17 |
| 153 | S309 (98.0) A54 | D783 @01-02 / 102.00 | O1565 25 @01-07 | G852 9/52 @01-07 (5) | L42 90 @01-08/01-08, L43 80 @01-12/01-12, L44 55 @01-14 late/01-14 |
| 153 | S309 (98.0) A55 | D785 @01-02 / 102.00 | O1569 32 @01-07 | G854 14/60 @01-07 (5) | – |
| 153 | S310 (73.0) A55 | D784 @01-02 / 102.00 | O1567 20 @01-07 | G853 9/50 @01-07 (5) | – |
| 182 | S307 (98.0) A54 | D780 @01-02 / 102.00 | O1559 25 @01-07 | G849 9/52 @01-07 (5) | L39 90 @01-08/01-08, L40 60 @01-12/01-12, L41 55 @01-14 late/01-14 |
| 182 | S307 (98.0) A55 | D782 @01-02 / 102.00 | O1563 32 @01-07 | G851 14/60 @01-07 (5) | – |
| 182 | S308 (73.0) A55 | D781 @01-02 / 102.00 | O1561 20 @01-07 | G850 9/50 @01-07 (5) | – |
| 138 | S295 (76.0) A21 | D762 @11-28 / 112.00 | O1523 24 @12-01 | G831 3/51 @12-01 (3) | L21 68 @12-04/12-04, L22 58 @12-08/12-08, L23 53 @12-10 late/12-10 |
| 138 | S295 (76.0) A23 | D764 @11-28 / 112.00 | O1527 31 @12-01 | G833 6/59 @12-01 (3) | – |
| 138 | S296 (77.0) A23 | D763 @11-28 / 112.00 | O1525 18 @12-01 | G832 3/48 @12-01 (3) | – |
| 426 | S297 (76.0) A21 | D765 @11-28 / 112.00 | O1529 24 @12-01 | G834 3/51 @12-01 (3) | L24 68 @12-04/12-04, L25 58 @12-08/12-08, L26 53 @12-10 late/12-10 |
| 426 | S297 (76.0) A23 | D767 @11-28 / 112.00 | O1533 31 @12-01 | G836 6/59 @12-01 (3) | – |
| 426 | S298 (77.0) A23 | D766 @11-28 / 112.00 | O1531 18 @12-01 | G835 3/48 @12-01 (3) | – |
| 433 | S253 (110.0) A24 | D715 @02-16 / 90.00 | O1486 17 @02-18 | G813 1/18 @02-18 (2) | L697 110 @02-19/02-19, L698 110 @02-21/02-21, L699 110 @02-23 late/02-23 |
| 459 | S1306 (110.0) A24 | D2271 @02-11 / 74.04 | O4771 14 @02-14 | G2296 2/43 @02-14 (3) | L700 110 @02-19/02-19, L701 110 @02-21/02-21, L702 110 @02-23 late/02-23 |
| 459 | S1306 (110.0) A25 | D2272 @02-11 / 74.04 | O4773 10 @02-14 | G2297 3/47 @02-14 (3) | – |
| 642 | S1462 (140.0) A107 | D2482 @10-13 / 112.70 | O5200 14 @10-16 | G2493 1/101 @10-23 (3) | – |
| 642 | S1462 (140.0) A191 | D2483 @10-13 / 112.70 | O5202 28 @10-16 | G2494 ?/100 @10-23 →10-26 (3) | – |
| 643 | S1464 (140.0) A107 | D2485 @10-13 / 112.70 | O5206 14 @10-16 | G2496 1/101 @10-23 (3) | – |
| 643 | S1464 (140.0) A191 | D2486 @10-13 / 112.70 | O5208 28 @10-16 | G2497 ?/100 @10-23 →10-26 (3) | – |
| 429 | S548 (140.0) A107 | D1148 @10-07 / 479.85 | O2395 115 @10-15, O2398 65 @10-24 late | G1217 0/318 @10-15 (3), G2524 93/100 @10-22 (7) | – |
| 429 | S548 (140.0) A108 | D1149 @10-07 / 479.85 | O2397 85 @10-15 | G1218 0/435 @10-15 (3), G2525 92/100 @10-22 (7) | – |
| 87 | S360 (130.0) A12 | D862 @05-22 / 77.87 | O1737 13 @05-26 | G931 8/102 @05-30 (7) | L77 65 @06-01/06-01 |
| 87 | S360 (130.0) A13 | D861 @05-22 / 77.87 | O1738 ? @05-30 →06-05, O1739 22 @06-07 late | G930 9/122 @05-30 (7) | – |
| 109 | S366 (–) A58 | D871 @03-24 / 271.52 | O1761 ? @04-04 →04-06, O1762 0 @04-06 | G940 39/378 @03-30 (3) | – |
| 109 | S366 (–) A61 | D872 @03-24 / 322.44 | O1760 44 @03-30 | G941 36/356 @03-30 (3) | L79 67 @04-06/04-06 |
| 161 | S208 (125.0) A173 | D648 @09-06 / 383.35 | O1352 30 @09-14 | G742 30/330 @09-17 (7) | – |
| 161 | S208 (125.0) A173 | D649 @09-06 / 255.50 | O1354 90 @09-14, O5217 83 @09-25 | G743 20/215 @09-17 (7), G2500 27/215 @09-25 (7) | – |
| 161 | S208 (125.0) A92 | D647 @09-06 / 638.85 | O1350 65 @09-14 | G741 50/535 @09-17 (7) | – |
| 189 | S415 (130.0) A139 | D946 @10-30 / 559.38 | O1931 144 @11-03, O1934 84 @11-09 | G1015 60/618 @11-02 (3), G2516 50/60 @11-12 (7) | – |
| 189 | S415 (130.0) A140 | D947 @10-30 / 559.38 | O1933 108 @11-03 | G1016 42/450 @11-02 (3), G2518 85/98 @11-09 (7), G2517 ?/98 @11-12 →11-18 (7), G2519 85/98 @11-18 late (7) | – |

</details>

### Buying logic recorded blind

For divisible money I assume stable delivery yield up to approved limits. Fund supported demand in increasing CPO order, maximizing expected outcomes at the spend the client can use. An instruction to minimize the blended ratio regardless of volume could stop at the cheapest placement. The request for useful spend, rollout to caps or a market split governs here. Reject an unusable rate, unauthorized scope or nonpositive incremental value. Compare integer cross-products, display rounded figures only after deciding. Keep cents. For hard unit capacity use at most floor(capacity × historical cents / qualifying count) cents. The only positive explicit unit cap in the database belongs to sample case 01.

- **523** — $591.40 / 270 beats $591.40 / 210. Both pass, 140/1757 and 60/770. L602 replaces $82 with $70. The request replaces the 11-10 joint $128 ceiling with $105 published and effective 11-16. Pune gets min($50, $105 − $70). Raising the joint limit by $15 releases the balance, a proposed test does not. L604 is public but effective only 11-21.
- **293 and 442** — Use the 06-02 signed forecast for 06-03, independent of the 05-22 historical ratios and of revisions published 06-03. L16 and L19 cap Seattle at $62, Boston allows $64. Exhaustive options are skip, Seattle alone ($60, 12 orders, 3/20 fails), Boston alone ($60, 8, 1/20 passes), both ($120, 20, 4/40 exactly passes), or the exclusive bundle ($100, 17, 1/12 and 1/18, total 2/30). Only 442 also requires ≤12% per market. Seattle’s 15% eliminates both standalones together there. The bundle wins by nine over Boston. Removing that extra rule restores the 20-order pair. The $20 balance buys no legal increment.
- **197** — Skip, A75 for $69 or A76 for $142, capacity included. Floor(69 × 130 / 432.60) = 20 vs floor(142 × 100 / 432.60) = 32. Both clear 18%. Choose 32 even though A75 has lower historical CPO. At $141.99 available only the smaller block fits. Another signed menu is needed to use the $13. Ignore O1941 until 04-25.
- **245 and 282** — Skip for $0 net or buy one $150 booking. Both return rates in each pair pass. For 245 the signed 2025 reconciliation reduces 140 to 90. Floor(150 × [90,110] / 661.25) gives [20,24]. Net equals 20 × ($10.50 − $0.75) − $150 = $45 versus 24 × ($7.40 − $0.75) − $150 = $9.60. For 282 use [196,154] before O2133. Floor(150 × [196,154] / 904.12) gives [32,25]. Net equals 32 × $5.35 − $150 = $21.20 versus 25 × $8.75 − $150 = $68.75. Contribution mix reverses the volume ranking. Under the same yields and incentive in 282, $7.49 gross on A33 would beat A34. Next-cycle terms do not apply.
- **492** — New York’s $943.32 / 276 is better but L387 sets both dollars and remaining units to zero. L388 is effective one day after the deadline. Massachusetts can take min($125, $77) at positive expected net $77 × (204 × $42 / $943.32 − 1) ≈ $622.38. Even 16 whole orders yield $595 after media. Reopen $78 with a new effective local release or higher backup authorization.
- **153 and 182** — $102 / 25 and $102 / 20 pass. The cheaper Northeast A55 fails at 14/60. Signed Northeast A54 limits $80 vs $60, plus $73 West. The separate Northeast cost-ownership example test costs 2 × $24 + $12 once = $60. The $43 balance is $17 short, $63 clears by $3. No result date, roster or throughput is promised. Increasing the smaller balance to $60 reopens the quote without cutting approved rollout.
- **138 and 426** — $112 / 24 and $112 / 18 pass. London A23 fails at 6/59. L22 and L25 plus West Midlands allow $58 + $77. Each $46 balance exactly covers two $23 arms. The earlier poster prompt requires 19 of 24 per arm at 21/day. Start 12-10 vs 12-11, add one delivery day then two review days, yielding 12-13 vs 12-14 for the 12-13 readout. Only the first fits. Move the latter approval up one day or extend review. The 12-11 decision date is separate.
- **433 and 459** — A24 costs $90 / 17 and $74.04 / 14 respectively. A25 in 459 costs $74.04 / 10. L698 and L701 bind at $110, leaving $30. For the same PDF, CTA and placement change only opening copy. Each mutually exclusive quote is a total. Standard $28 needs 24 of 30 per arm at 12/day. From 02-22 day zero add 2 + 2 days to 02-26, too late for 02-25. Accelerated $22 needs 16 at 16/day, 1 + 2 days to 02-25. With 17 available in 433, 16/arm is the maximum by readout. With 13 in 459, neither slot qualifies. Add three unique users per arm or move standard readout a day. S255 D717 has no usable outcome or secondary report and is ineligible. Its missing counts are never zero.
- **642 and 643** — On the authorized US Eastern scope, A191 at $112.70 / 28 beats A107 at $112.70 / 14. G2494 and G2497 remain pending until 10-26. Under the request’s fixed denominator and one additional misroute at most for each of two unresolved checkouts, 0 or 1 known among 98 gives 0–2% or 1–3% over 100. Tolerance is two or one more respectively. Fund Spanish only in the first. In the second, 1/101 clears for the English fallback. A certified upper bound of one more or a settled total ≤2 reopens Spanish. A partial adjudication is not a final observed 0/100.
- **429** — Both separate live audits have a measured zero. First-attempt shares 93/100 and 92/100 miss 94% despite 115 and 85 eventual successes from $479.85 each. Reopen only with ≥94% and zero live misroutes on the same authorized ad.
- **87 and 109** — $77.87 / 13 clears 11 and 8/102 passes. L77 binds. O1738 is pending, expected 06-05, published as O1739 only 06-07. Require ≥11 actual qualifying orders and ≤10% uninstalls for the challenger, or greater clearance for A12. In 109 O1762 reports exactly zero on $271.52, so CPO is undefined. Propose the conditional A58 edit. Fund A61 at $322.44 / 44 up to L79. More headroom or positive settled performance with publication failures ≤12% releases the balance.
- **161** — In ab-test_161 use arm_02’s 09-25 correction once. $383.35 + $255.50 over 30 + 83 retained beats $638.85 / 65. But (30 + 27)/(330 + 215) = 57/545 exceeds 10%. A92 clears at 50/535. A corrected total ≤54 returns at the same denominator would reopen the better CPO. The previous 50/545 passed.
- **189** — At equal spend 108 beats 84. G2517 supersedes G2518 and leaves the better candidate pending, despite 85/98 earlier. Fund the 50/60 alternative above 82%. A published pass with at least 81/98 by cutoff would flip it. Ignore workflow failures as a substitute for the practice-organization denominator.

None of these minimum sample sizes by itself establishes power. A genuine short observation window would remain partial until the required window closes. Missing source, measured zero, pending certification and projected counts each call for different treatment.
