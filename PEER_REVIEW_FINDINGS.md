# Independent peer review findings: campaign allocation agent

> Historical review. See [disposition](docs/PROJECT_STATE.md#disposition-of-the-independent-review) and [latest verification](HANDOFFS/results/06-correction-and-freeze.md). Dates and file references below describe the original review.

**Reviewer:** Antigravity (Claude Opus 5.5, high effort), independent cross-provider review · **Date:** 2026-12-12 (ET)
**Implementation:** `orchestrate-campaign-agent` `main` at `c2a5ec0`. `git diff --stat 8bef5df -- code tests requirements.txt` is empty, so the reviewed source is the `8bef5df` implementation.
**Official checkout:** `hackerrank-orchestrate-december26` `solution` at `44cc3a7`. Root `output.csv` is byte-identical to `runs/output.csv`.
**Constraints honoured:** No implementation, data, output or Git-history changes (`git status` clean in both repos before and after). All mutations ran in memory. I appended only the session and turn entries to the shared `log.txt`, as `AGENTS.md` requires. Interview prep, submission, trace export and redaction were not done.

**Independence protocol.** I read the contract (`AGENTS.md`, `problem_statement.md`, `output_json.md`, `README.md`) and wrote down expected decisions for 28 cases from raw SQLite, using my own read-only slicer (`src.py`, see the appendix), before opening any plan. I read `methods.md` after my source analysis and `review/COUNTEREXAMPLES.md` after my own mutation results.

---

## 1. Verdict

**The money layer holds up well. The weak points are the creative-clearance perception logic and the evaluator's handling of claims.** On every case I predicted independently, the agent booked the same ads, scopes and dollars. Replay is byte-identical. However, about 35 scored allocations depend on a bag-of-words visual match whose failure modes the evaluator cannot see. Several kinds of wrong client-facing claims also pass every check.

**Top three findings**

1. **F1 · High · demonstrated.** Creative clearance is a *relative* score, not an absolute check. One OCR miss on case 71 moves $150 to the footage the signed note explicitly excludes. In case 409, an image without the required tilted dresser still clears because of a `wood → dresser` heuristic. The evaluator passes both, because it reads clearance from the planner's own trace.
2. **F2 · High · demonstrated.** The evaluator checks numbers but not claims. Four untested alterations pass with all numbers unchanged:
   - an unsupported causal credit (219)
   - "translation alone doubled orders" (641)
   - a non-comparable peer rate promoted to a target (68)
   - a rationale that contradicts the booked option (293)

   The appendix's three probes (71, 219, 639) also reproduce. In the actual outputs I found 0/500 rationale–allocation contradictions, so this is a verifier gap, not an output defect.
3. **F3 · High/Medium · demonstrated.** Contract terms are parsed with exact-phrase regexes, and the evaluator mostly reuses the same wording. Paraphrasing one sentence changes the money:
   - 442: the per-market cap is ignored and $20 moves into a 15% Seattle buy.
   - 82: the shared cap is breached by $15.
   - 164: the duplicate-laden dashboard count of 27 replaces the signed 23.

   Apart from 642, the evaluator's own checks miss these. The code also carries dataset-specific constants copied from scored directives.

**What survived scrutiny (keep these):**
- Cutoff discipline, including `effective_on` for limits.
- Pending versus zero: 20/20 conditional-test cases are consistent.
- Decimal floor projections (case 59: 28.998 → 28).
- Fixed-option enumeration (293/442).
- Shared caps (82/207).
- Signed-replacement counts (the 164/323 pair).
- Worst-case bounds (642/643).
- Separate strata for refill cohorts (52/219).
- Translation credit (640 versus 641).
- Trial pricing and timing (426/433).
- **Peer data can never change spend.** Peers are excluded from `plan()`/`allocate()`, and the evaluator re-reads the sources.

---

## 2. Coverage: verified, suspected, untested

| Status | Items |
| --- | --- |
| **Verified by execution** | 28 hand-derived predictions against the agent (§4). An independent naive allocator over all 537 requests: 37/37 worked allocations and 430/500 scored allocations match exactly. I explained all 70 scored differences. Adding whole-block reservation and shared-cap rules (`refext.py`) resolved 29. Of the remaining 41: 35 are creative-gated, 3 contribution-term, 2 fixed-option, 1 worst-case. I checked each of those 6 non-creative cases by hand and the agent is correct. The 20-case pending/zero family is consistent. The existing commands all pass: sample 37/37, scored 500/500, mutation suite 46 categories rejected, replay `cmp` identical. My 12 new mutations (§6). The appendix's 3 probes reproduce as `accepted`. 0/500 rationale "Book $X for ad_Y" statements disagree with the allocations. |
| **Verified with original media** | 71 and 192 (JBL frames at 1.0/3.0/32.5/34.5 s): 0.4–4.4 s is forward-facing outdoor running with the training caption; 31.7–35.8 s is a side profile with the blue clip visible. 409 (IKEA): `ad_212` shows a tilted dresser with open drawers; `ad_213` is headline art. 513 (CHAGEE): `-01` is single-serve oolong; `-02` shows both matcha cups with the green top. **All four current decisions are correct.** |
| **Suspected, not demonstrated on real outputs** | Other creative-gated cases may hold the same fragility, but I verified only 6 with media. The evaluator's `net_unit` uses the first "published and effective on" date. `fixed_options` in the evaluator overwrites ties. `calendar_date` takes the first capitalised date. None of these is triggered by the current data. |
| **Untested** | A live Vision + MLX run (I used replay only). The other 28 test-price cases beyond 426/433 (the evaluator checks them, but I did not). The other ~29 creative-gated cases against media. The web sources in `methods.md` (not opened, because no finding depended on them). Any official score: **internal pass counts do not predict the official score.** |

---

## 3. Contract → architecture matrix

| Obligation (source) | Planner module · function | Evaluator check | Shares an assumption with the planner? | Failure seen |
| --- | --- | --- | --- | --- |
| Evidence at `as_of`; signed limits current (AGENTS, PS §Input) | `evidence.retrieve`, `attach_reports` | `sources.AuditDataset.case/verify`, `evidence_dates` | Partly: both filter on the literal "signed seven-day reconciliation" | P4 paraphrase |
| Primary/secondary from counts; status vocabulary (output_json) | `metrics.measure`, `guardrail`, `report_status` | `decision.facts`, `metrics_match` | Independent re-derivation | none |
| Budget, scope, ad and shared caps; objective (PS §Decision) | `bookings.allocate`, `allocate_fixed_options`, `Placement.room` | `decision.check_allocation`, `fixed_options` | **Yes:** both parse question text with near-identical regexes | P1, P2 |
| Creative eligibility and cited detail (PS §Match creative) | `placement.prepare_creative/_observe/_best_frame` | `decision.check_allocation` reads `creative_eligibility` from the **trace**; `comparisons.supported_reference` | **Yes:** the evaluator trusts the planner's clearance | P5, P6, appendix 71 |
| Completed A/B: arms, pooling, credit (PS §A/B) | `comparisons.analyze_comparisons/audit_arm/describe_changes` | `comparisons.completed_tests` | The overlap phrase list is planner-only; causal text is unchecked | E2b, E8, appendix 219 |
| Proposed test: one change, cost, timing (PS §A/B) | `design.commission`, `trials.assess_trial` | `comparisons.proposed_tests/validate_schedule`, `content.creative_terms` | Same quote grammar ("start date is day zero") | none in 426/433 |
| Peer as idea or benchmark only if comparable (PS §peer ads) | `evidence.retrieve` (brand match), `comparisons.peer_context`, `creative._peer_hypothesis` | `sources.benchmark_evidence` (blocks only the literal "aligned rate") | Partly | E3 |
| Rationale consistent with the plan | `explanation.rationale` | none | no check | E6, appendix 639 |
| Model use | Vision OCR/labels/faces → placement scoring; Qwen3-4B writes one hypothesis sentence plus self-review (121 calls each, 69 kept) and 1 headline | `content.draft_supported` | Same model drafts and reviews | Model text affects **no** decision |

---

## 4. Independent predictions compared with the agent

These were written from raw data before I opened any plan. "Match" means the same ads, scopes and dollars.

| Case | Rule I applied (source IDs) | My expected allocation | Agent | What would flip it |
| --- | --- | --- | --- | --- |
| 293 | Account-wide 10% on the combined rollout; current cap `ad-limit_16` $62 | S+B: `ad_13`/`scope_291` $60, `ad_12`/`scope_292` $60, 20 orders, 4/40 = 10% | match | Using future `ad-limit_17` ($57) → bundle |
| 442 | Plus the 12% per-market cap; Seattle standalone is 3/20 = 15% | Bundle $42 + $58; $20 unallocated | match | Paraphrasing the per-market sentence (P1) → S+B |
| 36 | Per-dollar contribution 280·22/1340.64 = 4.60 versus 4.18 | `ad_09` $125 | match | none plausible |
| 59 | floor(135·160/1024.2) = 21 → $46.65 net; `ad_102` floor(28.998) = 28 → $26.00 | `ad_101` $135 | match | Future revision `outcome-report_1669` / `ad-limit_738` |
| 164 / 323 | Signed 23 (`outcome-report_1879`) versus 17; in 323 the signed 13 (`report_2200`) → `ad_05` | 164 `ad_01`; 323 `ad_05` | match / match | 164 with future 13 → `ad_05` |
| 189 | `ad_140` latest audit pending (`secondary-report_2517`) → defer; `ad_139` 50/60 = 83.3% | `ad_139` $130 | match | `ad_140` audit settles ≥82% by cutoff → `ad_140` at $5.18 |
| 82 / 207 | Shared $110/$105; ad caps 72/53 and 70/50 | 72+38 / 70+35; $15 left | match | Paraphrased shared cap (P2) → $125 |
| 55 / 210 | Settled 0 (`outcome-report_1661`) versus pending (`report_1975`; the 0 in `report_1976` is future) | `ad_47` $60 + test / `ad_136` $62, no test | match | none |
| 642 / 643 | Worst case (0+2)/100 = 2% passes; (1+2)/100 = 3% fails → English `ad_107` 1/101 | `ad_191` $140 / `ad_107` $140 | match | One more known misroute in 642 |
| 52 | Refill `delivery_623` is an ineligible scope; no pooling; crop to the top 76% | `ad_71` $150 + crop | match | none |
| 58 | `ad_184` outcome pending until 09-01 (future 17+48 → $9.48 would beat $11.20) | `ad_131` $120 | match | Using future reconciliation → `ad_184` |
| 219 | Arm 2 replenished plus post-assignment pacing; 540 alone $11.00 versus control $8.46 | `ad_13` $130; no causal credit | match | Clean randomized roster |
| 388 / 455 | Current handoff (11-18) English versus Telugu; final counts 93/69 | `ad_216` / `ad_217` $120 | match | none |
| 640 / 641 | Language-only change (credit translation) versus language + CTA (whole ad) | `ad_189` / `ad_190` $120 | match | none |
| 426 | London `ad_23` 6/59 = 10.2% fails; `ad_21` cap $58; WM $77; test $46 fits budget; start 12-11 +1 +2 = 12-14 > 12-13 | 58 + 77; test misses deadline | match | Start on 12-09 → fits |
| 433 | Standard ends 02-26 (late); Accelerated 16 ≤ 17, ends 02-25 | `ad_24` $110; Accelerated $22 | match | 8 more recipients (future `ad-limit_699`) |
| 71 / 192 | Opposite signed handoffs on identical metrics | `ad_200` / `ad_201` $150 | match | **One OCR miss (P5) flips 71** |
| 513 | `ad_101` approved creative fails 31/348 = 8.9%; `ad_102` excluded artwork | hold $135 | match | Cancellation ≤8% → `ad_101` $135 |
| 470 / 477 | Both CHAGEE nets negative; 477 blocks 18 versus 12 | hold / `ad_12` $116 | match / match | none |

**Controls selected by the reviewer.** The selection rule was "the twin of a priority case with one changed fact", plus one I expected to pass. These were 323 (twin of 164), 455 (twin of 388), 513 (expected pass) and 470/477 (reservation family). All passed.

---

## 5. Findings

Labels: **[Defect]** is a demonstrated wrong output or verifier acceptance. **[Risk]** is a demonstrated mechanism with no wrong real output found. **[Preference]** is a judgement call.

### F1 · High · confidence high · [Risk in planner, Defect in verifier] Creative clearance is a relative bag-of-words rank

- **Where:**
  - `placement.prepare_creative`, lines 323–328: within a directive group, the highest score >0 is allowed, ties are all allowed, and everything else is blocked.
  - `_visual_terms`: `wood → furniture, dresser`; `faces>1 → family`; any OCR text → `headline`; `luggage → rider`.
  - `_best_frame`: "profile" means no face plus `people`.
  - Evaluator: `decision.check_allocation`, lines 213–215, takes `eligibility` from `evidence["creative_eligibility"]`. `comparisons.supported_reference` accepts any single observed token.
- **Expected:** Allow a creative only when the required cue is positively observed. A missing or uncertain cue means *unverified → hold*. Never pick the "least bad" option.
- **Actual:**
  - **P5 (case 71):** OCR text is blanked for frames at 0.4–4.4 s, with all other inputs unchanged. Allocation moves from `ad_200` $150 to `ad_201` $150, which is the side-profile footage the signed `ad-limit_819` excludes. Evaluator failures: **none**.
  - **P6 (case 409):** Both IKEA candidates get the headline photo's frames, with no tilted dresser, plus a `wood_processed` label. `ad_212` still gets $120. Evaluator: **none**.
  - **Appendix 71:** Flipping both clearance fields plus the allocation is `accepted`.
  - The stored references do not cite the required detail. For 409 the reference is "visual tags people, adult, structure, wood processed", not the tilted dresser or open drawers.
- **Exposure:** About 35 scored allocations differ from a creative-blind reference. Many are exact metric ties (for example 61, 64, 157, 304, 407, 452, 516), where the gate alone decides $120–160. Six that I checked against media are currently correct.
- **Regression tests:** Use the reviewer harness (`mutate.py`):
  - P5 must yield a hold or an explicit "unverified" exclusion, not `ad_201`.
  - P6 must yield $0 allocated.
  - The evaluator must fail both when given the planner's (wrong) trace.
  - 71, 192, 409 and 513 canonical outputs must stay unchanged.

### F2 · High · confidence high · [Defect in verifier] Claims are unchecked

- **Where:**
  - `evaluation/comparisons.completed_tests` checks numbers, arm IDs, `arm_N leads` and the substrings "button change"/"translation".
  - `sources.benchmark_evidence` fails only if the literal "aligned rate" appears.
  - `evaluation/main.evaluate` has no rationale ↔ allocation check.
- **Reproductions (all keep every number):**
  - **E2b (219):** Append "The new opening line caused the lower cost per order, so credit the caption and promote ad_146." → `[]`.
  - **E8 (641):** Append "Translating to Telugu alone doubled qualifying orders; the button change … had no effect." → `[]`.
  - **E3 (68):** Replace "Avoid using this rate as a target" with "Set the next creative test's engagement target at 2.97% to match New Balance." → `[]`. The peer figure is 14-day all-interactions (`outcome-report_4154`); the client figure is 7-day paid outbound clicks (`outcome-report_4153`).
  - **E6 (293):** Prefix "Book the two-market bundle: $42 Seattle and $58 Boston for 17 orders." to a plan that books S+B → `[]`.
  - **Appendix 219 and 639** → `accepted`.
- **Impact:** A wrong causal statement or a contradictory instruction to the client would ship with a PASS verdict. **Real incidence today: none found.** The outputs say "cannot be credited" (219) and "Translation alone cannot be credited" (641), and 0/500 booking statements contradict their allocations.
- **Regression tests:** The four mutations above plus the three appendix probes must fail. Include one valid conditional sentence ("reopen if the cohort settles at zero") that must still pass.

### F3 · High/Medium · confidence high · [Risk, shared by planner and evaluator] Phrase-bound contract parsing and dataset-specific constants

- **Where:**
  - Planner: `evidence.requirements` (regexes such as `cap in every funded market`, `shared cap covers … together`, `audit handoff records`, `worst-case`), the dispatch in `bookings.allocate` (`"fixed booking options"`, `"full-budget alternatives"`), and `attach_reports` (`"signed seven-day reconciliation"`).
  - Evaluator: `decision.check_allocation` and `sources.snapshot`, with near-identical regexes.
- **Reproductions:** Each paraphrases one sentence, in memory.

  | Probe | Paraphrase | Planner result | Correct | Evaluator, besides the request-integrity check |
  | --- | --- | --- | --- | --- |
  | P1 · 442 | "Each funded market must also keep uninstalls at or below 12%." | S+B $60 + $60 | bundle $42 + $58 | passes |
  | P2 · 82 | "draw on one combined ceiling: $133 … revised to $110" | $72 + $53 = $125 | ≤$110 | passes |
  | P3 · 642 | "worst-case" → "maximum possible" | switches to English `ad_107` | Spanish `ad_191` | catches it: different regex |
  | P4 · 164 | "seven-day" → "7-day" | count 27 (dashboard) | 23 (signed) | passes |

  On genuinely new wording, `source_records` would not fire.
- **Hard-coded scored-set constants:**
  - `design.targeted_change` has a 28-phrase `subjects` list ("training caption", "dark device", "same phones", "green-sweater", "open drawers", …) and case-shaped instructions ("Reshoot with two cups…", "Do you have four eligible phones…").
  - `comparisons.translation`: "Marathi for Nashik/Parbhani".
  - `creative._peer_hypothesis`: 7 regex templates.
  - `design.commission` new-brief text is van/fleet specific.
- **Distribution shift:** 0 of 37 samples contain any of these families: placement approval, store address, fixed bookings, no-partial blocks, shared caps, test quotes, worst-case, settled-zero, signed seven-day. The scored set has 2–30 cases of each. Sample validation therefore cannot calibrate them.
- **Impact:** The challenge explicitly warns against regex-only and hard-coded solutions. Robustness to unseen phrasing is low, and the evaluator would not notice.
- **Regression tests:** A paraphrase suite with at least 3 variants per family must reproduce the canonical allocations. A grep test must show no case-derived phrase lists in `code/`.

### F4 · Medium · confidence high · [Defect, low cost] Worked-sample validation is weak and output keys diverge

- My 60-line naive allocator matches **37/37 worked allocations**. A sample pass shows that baseline mechanics work, nothing more.
- `validate_samples` does not compare field names:
  - Worked `decision_metrics_json` uses `qualifying_outcomes` (266/270 entries). The agent emits `outcomes` (1574/1574) and never `qualifying_outcomes`.
  - Worked creative entries use `reason`/`source_id`. The agent uses `delivery_id`/`timestamp_ms`.
- **Impact:** This is uncertain. It matters if a grader reads the worked key names.
- **Fix:** Emit `qualifying_outcomes` alongside `outcomes`, and add `source_id` to creative entries in `metrics.measure` and `creative.propose_creative`.
- **Test:** The set of worked keys must be a subset of the agent's keys in every column.

### F5 · Medium · confidence high on the numbers · [Preference about language; Risk to claims] Uncertainty and power are only mentioned

- 178 of the 416 scored cases with two or more feasible candidates have **top-two efficiencies that are statistically indistinguishable** (Poisson z < 1.96). For example, 71: 69 versus 51 at equal spend, z = 1.64. Keep the point-estimate allocation, because the worked plans do the same.
- But findings such as "arm_02 leads … +18 outcomes" need an interval. Proposed slots with 16–19 users per arm (433, 426) have a minimum detectable difference of roughly **45–50 percentage points** (80% power, α = 0.05, p ≈ 0.5). "Feasible" should not read as "informative".
- `methods.md` cites Lewis & Rao and Microsoft ExP, but the code only emits the string "Check power".
- **Fix:** Add the interval in `comparisons.summarize_metric` and an MDE in `trials.assess_trial`.
- **Test:** The 71 finding contains an interval, the 433 proposal contains an MDE, and allocations are unchanged.

### F6 · Medium-Low · confidence medium · [Preference/Risk] Peer creative ideas are templates; peer isolation is solid

- `creative._peer_hypothesis` picks one of 7 ideas by regex order:
  - **160 (Lindt):** The idea is "lead with the holiday occasion". The client's Cadbury cut already opens "Send a free gift secretly". Lindt's distinctive detail, "Chocolate Gifts Delivered to your Door", is missed because the delivery template also requires a discount word.
  - **68 (New Balance):** The idea is "move size availability to headline". The peer's cited detail is "Up to 40% off … participating stores … through Dec 28", so the idea does not come from it.
- Event-name equality is treated as a comparable outcome (72/331 Meesho, 377/601 Dunkin'). The same string at another company is not the same event.
- **Keep:** Funding invariance. Peers never enter `plan()`, and every allocation in the 20 peer cases equals the client-only optimum.
- **Test:** Multiply every peer count by 10 in memory → identical allocations in all 20 peer cases. Each peer idea must quote a peer copy or OCR span that is not already present in the client creative.

### F7 · Low · [Risk] Latent evaluator parsing hazards (not triggered)

- `decision.net_unit` takes the first effective date.
- `decision.fixed_options` keys `valid` by order count, so ties overwrite.
- `comparisons.calendar_date` takes the first `[A-Z][a-z]+ \d{1,2}`.
- **Test:** Add a synthetic request with two contribution revisions (one future) and a tie between two fixed options.

### F8 · Low · [Preference] `methods.md` traceability

| Reference | Implemented as | Gap | Effect if removed |
| --- | --- | --- | --- |
| Google conversion lag | Cutoff filter; pending ≠ 0 | none | none on spend (the rule stays) |
| Gordon et al. (Kellogg) | `audit_arm` overlap phrase list | No randomization check for "single change" | none |
| Blake/Nosko/Tadelis | Peers excluded; strata kept separate | No mix-shift test | none |
| Incubeta (vendor case) | nothing | Narrative only; vendor-reported 16.7% | **none: remove or label as an anecdote** |
| Microsoft ExP | One change, guardrail, unit from the brief | Power is a string | none |
| Lewis & Rao | "Keep A if inconclusive" | No intervals | none |
| Google/Kantar ABCD | `_segment_edit` uses CTA per 100 starts to pick an opening, never to fund | none | none |

No external figure enters any dollar calculation. This is verified in the code: `metrics.py` and `bookings.py` contain no constants from research.

---

## 6. Mutation and positive-control register (reviewer-designed)

| ID | Type | Case | Change | Result |
| --- | --- | --- | --- | --- |
| C1 | Control | 11 cases | Re-run the planner in memory from source | 11/11 identical to canonical; evaluator `[]` |
| P1–P4 | Planner paraphrase | 442, 82, 642, 164 | One sentence reworded | 4/4 decisions or counts change; the evaluator catches only P3 |
| P5 | Perception | 71 | OCR blanked in the served window | $150 → excluded footage; evaluator `[]` (**FN**) |
| P6 | Relative clearance | 409 | Neither image shows the required cue | $120 still booked; evaluator `[]` (**FN**) |
| E2b | Claim, numbers intact | 219 | Causal credit appended | `[]` (**FN**) |
| E3 | Peer claim | 68 | Non-comparable rate made a target | `[]` (**FN**) |
| E6 | Contradiction | 293 | Rationale names the bundle | `[]` (**FN**) |
| E8 | Claim | 641 | Translation-only credit | `[]` (**FN**) |
| E1 | Clearance swap, inconsistent fields | 71 | Eligibility flipped only | Caught (`required_media`, `creative_terms`): **TP** |
| E4 | Wrong leader | 643 | "arm_02 leads" | Caught: **TP** |
| E5 | Future clearance in evidence | 293 | Injected `ad-limit_17` | Caught (`source_records`, `evidence_at_cutoff`): **TP** |
| Appendix | Prior probes | 71, 219, 639 | As published | 3/3 `accepted`: **reproduced** |

**False positives found:** none. No correct real output failed any check, and the 500/500 and 37/37 baselines are clean. **False negatives:** 6 of mine plus 3 from the appendix.

---

## 7. Peer comparison matrix

The agent's verdict is shown first, then my assessment.

| Client · peer | Cases | Evidence IDs (peer · client) | Admissible use | Material mismatch | Effect on today's spend | Next test |
| --- | --- | --- | --- | --- | --- | --- |
| Nike · New Balance | 68 / 384 | `delivery_1977`, `outcome-report_4154/4155` · `delivery_1974`, `report_4153`; 384: `delivery_2225`, `report_4676` · `delivery_2222`, `report_4675` | 68: idea only. 384: descriptive outbound-click CTR (3.02% versus 1.87%), same 7-day window | In-store sale versus retained online order; 68 compares a 14-day all-interactions window | None: `ad_92` $125 in both | Size-availability cue. **Ground the idea in a peer detail** (store/date validity) |
| Flipkart · Meesho | 72 / 331 | `delivery_1984`, `report_4169` · –; `delivery_2187`, `report_4594` · `delivery_2184`, `report_4593` | 72: idea; 331: descriptive CTR | The same event string at a different platform is not the same event; Meesho bundles a discount | None: `ad_85` $120 | Delivery-eligibility cue without the incentive (sound) |
| JBL · Anker soundcore | 106 / 359 | `delivery_2014`, `report_4231` · `delivery_2011`, `report_4230`; `delivery_2203`, `report_4628` | 106: descriptive; 359: idea | Reviewer endorsement; different product | None: `ad_117` $150 | Product-in-use close-up (reasonable; the call-clarity angle is unused) |
| Target · Best Buy | 131 / 494 | `delivery_2024`, `report_4252` · `delivery_2021`, `report_4251`; `delivery_2290`, `report_4809` | 131: descriptive; 494: idea | Garmin units versus Apple units | None: `ad_09` $125 | Occasion framing (plausible) |
| Cadbury · Lindt | 160 / 229 | `delivery_2050`, `report_4307` · `delivery_2047`, `report_4306`; `delivery_2096`, `report_4403` | 160: descriptive; 229: idea | Paid gift order versus free gift claim | None: `ad_21` $135 | **Idea duplicates the client's framing; test delivery-promise wording instead (F6)** |
| Stripe · Square | 170 / 300 | `delivery_2057`, `report_4322` · `delivery_2054`, `report_4321`; `delivery_2159`, `report_4535` | 170: descriptive; 300: idea | First merchant payment versus test-mode checkout | None: `ad_107` $140 | Two-clause headline (peer OCR "Easy to set up. / Ready to sell." supports it) |
| Samsung · Google Pixel | 176 / 283 | `delivery_2064`, `report_4337`; `delivery_2143`, `report_4500` · `delivery_2140`, `report_4499` | 176: idea; 283: descriptive | Feature-demo completion versus retained switcher order | None: `ad_41` $160 | On-screen emphasis (generic template) |
| CHAGEE · Gong cha VN | 190 / 193 | The cited `delivery_2071`/`2078` are **CHAGEE's own** (ineligible pooled scope) · peer `delivery_740`, `report_1081/1082` | Idea only | Vietnam, Instagram, `vi`; `next_step_started`; mint drinks | None: `ad_102` $135 | Tighter product crop. The agent correctly flags the client-owned reference |
| Renault · Ford Pro UK | 275 / 371 | 275: brief from `ad_76` plus the peer's workday motif; 371: `delivery_2211`, `report_4646` · `delivery_2208`, `report_4645` | 275: creative brief; 371: descriptive | Enquiry versus attended test drive; small peer denominator (9,000 impressions) | None: 275 `ad_76` $130 (`ad_75` fails 33% no-show), 371 `ad_75` $155 | Van-in-workday still; headline drafted by the model |
| Starbucks · Dunkin' | 377 / 601 | `delivery_2218`, `report_4661`; `delivery_2348`, `report_4930` · `delivery_2345`, `report_4929` | 377: idea; 601: descriptive | Same event string, different brand; breakfast bundle offer | None: `ad_13` $130 | Product framing (generic) |

**Assessment.** The external peer evidence influences no dollar. It affects only rationale text and one creative suggestion per case. The comparability gate (same event and definition in a matched eligible client row) is correct for "descriptive versus not". The idea generator is the weak part. Removing every peer row changes 0 allocations, which I verified by the code path and the evaluator's source re-read.

---

## 8. Next-iteration roadmap

| # | Fix | Owner module | Client impact · frequency · effort · regression risk | Acceptance test |
| --- | --- | --- | --- | --- |
| 1 | Tri-state absolute clearance (`cleared` / `excluded` / `unverified → hold`). Each directive clause becomes a required cue with quoted evidence. No relative winner; ties need explicit evidence | `placement.py`; evaluator `decision.check_allocation`, `comparisons.supported_reference` re-derive clearance from directive + observations | High · ~35 cases · M · M | P5 → hold; P6 → $0; evaluator fails both; 71/192/409/513/241/579 unchanged |
| 2 | Structured claims: `support ∈ {none, whole_ad, single_change}`, `benchmark_use ∈ {idea, descriptive, target}`, `booked_option`; render the prose from these fields; the evaluator checks the enums against re-derived validity, with a causal-verb backstop | `comparisons.py`, `explanation.py`; evaluator `completed_tests`, `benchmark_evidence`, new `rationale_consistency` | High · all A/B and peer cases · M · L | E2b, E3, E6, E8 and appendix 219/639 rejected; a valid conditional sentence passes; 500 baseline unchanged |
| 3 | One typed contract-term extractor (model-assisted, schema-validated, cached by hash) feeding planner **and** a separately written evaluator extractor; paraphrase suite | `evidence.requirements`, `bookings.allocate` dispatch; evaluator | High · ~180 rule-bearing cases · M/L · M | P1/P2/P4 reproduce canonical allocations; ≥3 paraphrases per family |
| 4 | Output key alignment (`qualifying_outcomes`, creative `source_id`) and key checks in `validate_samples` | `metrics.measure`, `creative.propose_creative`, `evaluation/main.validate_samples` | Unknown, possibly high · all rows · S · L | Worked keys ⊆ agent keys in every column |
| 5 | Interval in analyzed findings; MDE for quoted slots; "directional only" wording when the MDE exceeds 20 points | `comparisons.summarize_metric`, `trials.assess_trial` | Medium · 121 tests · S · L | Allocations unchanged; 71/433 text contains interval/MDE |
| 6 | Peer idea must cite a peer span that the client creative lacks; a model may propose it, the reviewer checks for novelty | `creative._peer_hypothesis` | Low-Medium · 20 cases · S · L | 160 references the delivery-to-door line; peer ×10 invariance test |
| 7 | Remove case-derived constant lists (`subjects`, cue instructions, Marathi rule, fleet brief) or make them generic | `design.py`, `comparisons.py` | Robustness and judging risk · S · M | grep test finds none; 500 baseline diff limited to text |
| 8 | Trim `methods.md` (drop or relabel Incubeta); map each reference to a function | `methods.md` | Low · S · none | Every reference names a function and a test |

**A simpler alternative architecture.** Keep the deterministic retrieve → metrics → allocate core, which is the proven part. Replace OCR + labels + bag-of-words with **one vision-language call per creative-gated delivery** that returns `{clause, present: yes/no/unsure, evidence: "quote or region", timestamp}` against the parsed directive. Replace the 4B hypothesis writer with nothing, or with the term extractor in #3.
- **Trade-offs:** About 40 cases × 1–2 images is roughly 80 multimodal calls, so higher cost and latency than now. Nondeterminism is managed by hash caching and replay. Coverage is better (explicit evidence for each clause) and much easier to audit.
- **New roles:** Add exactly two, each justified by a measured failure: a *contract-term extractor* (P1–P4) and a *visual clearance verifier* (P5/P6). No further agents are warranted by the evidence.

**Recommended next pass:** #1, then #2, then #4, in one branch. These carry the highest impact and are the cheapest to verify. Then #3.

**Stopping condition:**
- All 9 false negatives in §6 are rejected or handled.
- P1–P6 yield the correct decisions.
- 37/37 samples still pass.
- Replay is byte-identical except for declared, reviewed case diffs.
- The full-run allocation diff against `runs/output.csv` is limited to cases each justified in writing.

---

## Appendix: reproduction

Scripts live in the reviewer's artifact folder (read-only on the repositories, standard library only):
- `src.py`: independent slicer for raw SQLite, with future rows flagged.
- `refalloc.py` and `refext.py`: naive reference allocator and rule extensions, compared against the agent.
- `mutate.py`: P1–P6 and E1–E6, run from `orchestrate-campaign-agent/` with `python3 -B …/mutate.py`.
- Evidence images: `jbl_grid.png`, `chagee_01_02.png`.

Scratch folder retained by the original reviewer. Machine-specific path omitted from this copy.

Existing checks were run exactly as listed in `PEER_REVIEW.md` §"Compare your predictions". Results: sample 37/37, scored 500/500, mutation suite 46/46 categories rejected, replay `cmp` identical.

Exact next command after implementing #1: `python3 -B …/scratch/mutate.py` (expect P5/P6 to change to hold), then the four existing commands.
