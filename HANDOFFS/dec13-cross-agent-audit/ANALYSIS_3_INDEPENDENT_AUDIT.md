# Analysis 3 — Independent Clean-Room Forensic Audit & Presentation Review

> **Historical Audit Record (December 13, 2026):** This sanitized multi-agent audit evaluated the December 12 freeze (`1ab7eff` / `cffa79f`) prior to the final December 13 hardening pass. Technical findings from this round (`F2` Spanish language and `es-US` audience audit, `D1` GitHub OCR citation label, `F4` medium-appropriate cue proposals, `F7` excluded-cohort rationales, and documentation fixes) were subsequently implemented, verified (`80/80` unit tests, `9,001/9,001` rejected mutations), and promoted to `main` in [dec13-candidate.md](../results/dec13-candidate.md). Personal paths, session identifiers, and interview-only notes have been removed for public archival.

> **Analysis ID:** Analysis 3 (Independent Clean-Room Review)  
> **Reviewer:** Antigravity (unbiased clean-room audit)  
> **Date:** 2026-12-13 (06:05–06:35 ET)  
> **Official Challenge Repo:** `hackerrank-orchestrate-december26` (`solution` @ `44cc3a7`)  
> **Private Solution Repo:** `orchestrate-campaign-agent` (`main` @ `1ab7eff`; viewer package `480b603`; decision freeze `cffa79f`)  
> **Verified Frozen Release Evaluated:** `orchestrate-campaign-agent/runs/guide-check/release/`  
> - `output.csv` SHA-256: `28e5dae7fabc4dd5bf6e1c29801dba79c82c9577be60be2b58198dfd567f2430` (matches `runs/output.csv`)  
> - `code.zip` SHA-256: `bdf052fe4c74d464257dea343adaa14195b600e09fd937f0c3277e7d1cfc1eba` (44-file portable release)  
> **Constraints Honored:** Strictly read-only audit. Neither Git repository (`hackerrank-orchestrate-december26` nor `orchestrate-campaign-agent`) was modified (`git status` clean in both).

---

## Paste-Ready Summary Block for Integrator / Next Agent Chat

> Read `HANDOFFS/dec13-cross-agent-audit/ANALYSIS_3_INDEPENDENT_AUDIT.md` . **Analysis 3** performed a full clean-room rebuild + direct eye inspection of all 41 multimodal assets across 500 scored requests + 37 worked samples **before** reading the solution code, then audited the frozen release (`cffa79f` / `480b603` / `1ab7eff`), official checkout (`44cc3a7`), test suite, dashboard, and presentation. **Headline:** **500/500 exact allocation match** (and 37/37 samples, 66/66 creative-gated cases), confirming the financial/allocation engine is rock-solid. However, Analysis 3 uncovered **9 NEW findings missed by all prior reviews and all 69 tests / 8,963 mutations**, led by: (1) **CRITICAL submission blocker** — `hackerrank-orchestrate-december26/{output.csv,code.zip}` are stale Dec 12 09:37 pre-freeze files (500/500 rows differ) and `chat_transcript.zip` + `agent-trace.zip` are missing; (2) **HIGH code & evaluator bug** — Spanish copy and `es-US` audience language are missed in `case_642` and `case_643` (explicitly required by `problem_statement.md:30`); (3) **HIGH rubric gap** — the HackerRank page's explicit warning against deterministic/regex-only code is unaddressed in `README.md`; plus 6 Medium output/presentation defects (25 canned `"cue prominence"` templates including 6 static JPGs citing `"duration"`, 7 raw Apple Vision OCR garble leaks, 332 ineligible scopes in `decision_metrics_json`, `case_52` rationale runner-up omission, 7 conservative non-random multi-delivery flags, and `case_429` doc phrasing / `case_371` `"commuters"` drift). Reconcile Analysis 3 against Analyses 1 & 2 before final freeze and upload.

---

## 1. Executive Verdict & Scorecard

| Audit Dimension | Grade / Score | Evidence Summary |
| --- | --- | --- |
| **Budget & Allocation Math (500 cases)** | **100%** (500/500) | Clean-room solver matched 37/37 worked gold samples and 500/500 scored allocations (351 full, 145 partial, 4 held; 0 objective ties). |
| **Multimodal Visual Clearance (66 cases)** | **100%** (66/66) | All 41 unique image/video assets rendered via ffmpeg contact sheets and eye-inspected independently; 0 approval/block disagreements. |
| **Existing Automated Verification** | **PASS** | Re-ran and verified: 69/69 unit tests, 500/500 evaluator checks, 37/37 worked checks, 500/500 independent budget ledgers (478 divisible + 22 discrete). |
| **A/B Attribution & Language Audits** | **86%** | Strong overall (640/641, 219, 122/446, 374/598), **except Spanish + `es-US` missed in `case_642`/`643`** by both solver and evaluator. |
| **Creative Proposals & Output Polish** | **74%** | 25 awkward `"cue prominence"` templates (6 static JPGs citing `"duration"`, 2 boosting contrast on black-on-`#FFFFFF`, 6 generic fallbacks), 7 raw OCR garble leaks, 332 ineligible scopes + 494 unrounded floats in `decision_metrics_json`. |
| **HackerRank Agentic Rubric Alignment** | **72%** | Challenge webpage explicitly warns against deterministic/regex-only code; Qwen3 runs post-allocation (163 calls, 40,467 tokens, 0/500 allocation impact) and this tradeoff is not directly defended against that specific rubric warning in `README.md`/`INTERVIEW.md`. |
| **Presentation, Dashboard & Interview Prep** | **87%** | Portable dashboard (`dashboard/`) are high quality and SHA-synced; missing 5 edge-case families (`case_54`, `189`, `43`, `37`, `275`), rubric defense, and accurate `case_429` phrasing. |
| **Submission Packaging State (Current)** | **35% (BLOCKED)** | Official root `hackerrank-orchestrate-december26/{output.csv,code.zip}` are stale Dec 12 09:37 artifacts; `chat_transcript.zip` and `agent-trace.zip` do not exist yet. |

---

## 2. Clean-Room Methodology & Comparison Results

### Independence Protocol
1. Read only the challenge contract (`Are the Campaigns Working_ _ HackerRank.html`, `problem_statement.md`, `dataset/output_json.md`, `AGENTS.md`, `SUBMISSION.md`), all 8 SQLite databases in `dataset/`, all 30 markdown briefs in `dataset/campaign_briefs/`, `sample_marketing_requests.csv`, `sample_output.csv`, and `marketing_requests.csv`.
2. Rendered 5 ffmpeg contact sheets covering all **41 unique visual/video assets** across all multimodal/creative-gated cases (including timestamped video segments) and visually verified every asset by eye before reading solution code.
3. Built a standalone clean-room solver (`independent_solver.py`) from scratch and compared its 537 outputs against `sample_output.csv` and `orchestrate-campaign-agent/runs/output.csv`.

### Comparison Outcomes
- **Gold Worked Samples:** **37 / 37 exact allocation match** on first run.
- **Scored 500 Cases:** Initial clean-room pass matched **491 / 500**. All **9 initial diffs** (`case_82`, `207`, `221`, `332`, `333`, `375`, `392`, `416`, `523`) were explicit dated two-ad **shared ceilings** in the request text (e.g., `case_82`: `$110` combined cap across `ad_135` + `ad_136` out of `$125` budget → `$15` unallocated). The existing solution handled **all 9 correctly**, yielding **500 / 500 (100.0%) exact allocation agreement** with **0 ties**.
- **All 4 Full Holds Independently Verified Exact:**
  - `case_429` (Stripe, `$140` held): Both `ad_107` (93%) and `ad_108` (92%) fail the `>= 94%` first-attempt floor. *(Important nuance: both already passed `0/318` and `0/435` live-mode misroutes.)*
  - `case_470` (CHAGEE, `$135` held): Both exclusive full-budget reservations have negative projected net value (`-$44.00`, `-$35.25`).
  - `case_513` (CHAGEE, `$135` held): `ad_101` (approved dual matcha cups) fails cancellation guardrail `31/348 = 8.91% > 8%`; `ad_102` (single oolong cup) is visually excluded.
  - `case_639` (Amul, `$150` held): Bottom 24% of `media/amul/nashik-scooping-parlour-1931441694681199.jpg` displays a **Sambhajinagar** address (`PLOT NO.-29, GUTTA NO-170, MAHAVEER NAGAR CIDCO, WALUJ MAHANAGAR, SAMBHAJINAGAR, MAHARASHTRA-431136`), and production is locked (no crop allowed).
- **All 66 Creative-Gated Cases Verified by Eye (66/66):** 12 visual placement clearance + 30 multimodal trafficking handoff + 4 Amul Nashik crop/lock + 20 question-text placement approvals — **100% agreement**.

---

## 3. Verified Prior Fixes vs. NEW Findings in Analysis 3

### Already Verified Fixed in Freeze (`cffa79f` / `480b603`) — Do Not Re-File
- `case_122` & `case_446` (CHAGEE oolong): SKU-level deduplicated oolong measurement separated from campaign switching metric.
- `case_374` & `case_598` (DailyObjects cue order): Arm A explicitly defined as prepared colour-first version so A and B cannot be identical.
- `case_454` (Apple silver phone): Unsupported "popular" hypothesis removed cleanly.
- `case_303` (carousel cover order) & `case_326` (scheduled preview + checklist): Verified separately in `placement.py` and `evaluation/clearance.py`.
- `case_388` & `case_455` (Telugu line break): Rendered-width preflight guard added.
- `code/trace_integrity.py`: Enforces exact 500 unique IDs and rejects conflicting duplicated replay entries.
- `dashboard/` (`480b603`): Ships cleanly inside 44-file `code.zip` and serves archived `evaluation/scored_traces.jsonl` on loopback only.

### 9 NEW Strict Findings Uncovered by Analysis 3

#### F1 · [CRITICAL — SUBMISSION BLOCKER] Official Submission Folder Is Stale & Missing `chat_transcript.zip`
- **Where:** `hackerrank-orchestrate-december26/`
- **Evidence:**
  - `hackerrank-orchestrate-december26/output.csv` (Dec 12 09:37, SHA-256 `45fc7102ed4ec76a610f31ef8732a0138b35267ba9b3109a53f00e91405073d1`) differs on **500/500 rows** from verified freeze `orchestrate-campaign-agent/runs/guide-check/release/output.csv` (Dec 12 12:08, SHA-256 `28e5dae7fabc4dd5bf6e1c29801dba79c82c9577be60be2b58198dfd567f2430`): `decision_metrics_json` (500 diffs), `rationale` (216), `creative_recommendations_json` (173), `evidence_refs_json` (151), `comparisons_json` (135).
  - `hackerrank-orchestrate-december26/code.zip` (Dec 12 09:37, SHA-256 `706bc29e789b...`) is **pre-freeze** — missing `code/scenes.py`, `code/trace_integrity.py`, `code/evaluation/claims.py`, `code/evaluation/clearance.py`, `dashboard/`, `review/check_budgets.py`, and all `tests/test_*.py`, and ships old `usage_report.md` (47,070 tokens instead of 40,467).
  - `chat_transcript.zip` and `agent-trace.zip` (required by `SUBMISSION.md`) do **not exist anywhere** in the workspace. `log.txt` ends at `2026-12-12T12:17:59-05:00` (1,140 lines).
- **Recommended Action:** Do NOT upload current root files. Promote verified release (or freshly rebuilt release after approved Tier-2 fixes) into `hackerrank-orchestrate-december26/`, append final turns to `log.txt`, export `agent-trace.zip` per `agent_trace_instructions.md`, and package `chat_transcript.zip` with both files at archive root.

#### F2 · [HIGH — CODE & EVALUATOR BUG] Spanish Language Comparison Missed in `case_642` & `case_643`
- **Where:** `orchestrate-campaign-agent/code/comparisons.py` (lines 74–81) and `orchestrate-campaign-agent/code/evaluation/comparisons.py` (line 38).
- **Contract Violated:** `problem_statement.md` line 30 explicitly requires: *"For a language comparison, check both the language of the ad copy and the audience's language setting."*
- **Evidence:** Both functions detect language strictly via non-Latin Unicode ranges (`\u0c00-\u0c7f` Telugu, `\u0900-\u097f` Devanagari) and classify **all Latin text (`[a-zA-Z]`) as `"English"`**.
  - In `case_640`/`641` (Telugu) and `case_639` (Marathi), `varied` properly emits `["caption language (English to Telugu)"]` / `["caption language (English to Marathi)"]`.
  - In `case_642` & `case_643` (Stripe US Eastern, `es-US` audience, English `ad_107` vs Spanish `ad_191`: *"Prueba el proceso de Payment Link en modo de prueba."*), `varied` only emits `["copy (Try the Payment Link workflow in test mode. vs Prueba el proceso de Payment Link en modo de prueba.)"]` and **never identifies Spanish or checks/cites the `es-US` audience language setting** in `finding` or `rationale`.
  - Because `evaluation/comparisons.py:38` shares the identical script-only heuristic, all 500 local evaluator checks and 69 unit tests passed silently.
- **Allocation Impact:** 0/500 dollars affected (`case_642` books `$140` `ad_191`; `case_643` books `$140` `ad_107`).
- **Recommended Fix:** Add lightweight Spanish detection (diacritics + Spanish stopword/lexical cues such as `prueba`, `el`, `proceso`, `en`, `modo`, `de`, `para`, `con`, `sin`) in both `comparisons.py` and `evaluation/comparisons.py`, emit `caption language (English to Spanish)`, and surface the `es-US` audience language setting in the finding/rationale + add a regression test.

#### F3 · [HIGH — STRATEGIC RUBRIC RISK] Explicit HackerRank Penalty Warning on Deterministic/Regex Code Unaddressed
- **Where:** `Are the Campaigns Working_ _ HackerRank.html`, `orchestrate-campaign-agent/README.md`, `code/design.py`, `code/placement.py`, `code/creative.py`, `code/scenes.py`.
- **Evidence:** The challenge page explicitly states:
  - *"Avoid having just deterministic or regex based code since that would lead to decrease in the score."*
  - *"Must avoid hardcoded test labels or file-specific answers."*
- Currently 100% of retrieval, metrics, optimization, and A/B reconciliation is deterministic Python + regex; `Qwen3-4B` averages 0.326 calls/request (163 calls, 40,467 tokens), runs only post-allocation, and disabling it changes **0/500 allocations** (only wording in 76 plans). Meanwhile, `design.py`, `creative.py` (`_peer_hypothesis` 10-tuple regex), `placement.py` (`_screen_match`, `_witness`), and `scenes.py` contain dataset-shaped regexes (e.g., `"single-cup framing"`, `"test drive" + "fleet"`, `"top 76%"`).
- **Recommended Action:** Do NOT rewrite the financial optimizer to use an LLM right before submission (too high regression risk). Instead, add an explicit architectural rationale paragraph to `README.md` directly confronting this rubric line: (1) highlight real multimodal ML inference that *does* drive eligibility (915 Apple Vision calls + 11 SigLIP zero-shot scene batches + 163 Qwen3 drafting/cue/critique calls), (2) explain why commercial financial accounting stays deterministic to prevent hallucinated spend violations, and (3) articulate the concrete hybrid roadmap (structured-output LLM contract/language extraction verified by deterministic spans/invariants).

#### F4 · [MEDIUM — PROPOSAL QUALITY] Nonsensical Canned `"cue prominence"` Template Across 25 Multimodal Cases
- **Where:** `orchestrate-campaign-agent/code/design.py` (lines 133–135) and `code/specialists.py` (line 99 banlist).
- **Evidence:** 25 of 26 `"cue prominence"` proposed tests (`case_71, 78, 86, 93, 126, 127, 192, 216, 228, 246, 249, 268, 305, 376, 379, 391, 397, 409, 435, 454, 456, 536, 588, 612, 627` — every one except custom-overridden `case_394`) emit:
  `"Increase background contrast around the approved detail “<cue>”. Preserve its wording, color, position and duration."`
  - **6 static `.jpg` cases (`case_78, 93, 305, 409, 454, 588`)** ask designers to preserve `"wording… and duration"` on still images with no duration or wording.
  - **2 physically impossible cases (`case_93` black iPhone, `case_588` all-black Nike Air Monarch):** Already shot on pure `#FFFFFF` white studio backgrounds — maximum contrast already exists.
  - **6 generic fallback cases (`case_249, 379, 409, 536, 612, 627`):** Qwen3 cue extraction was rejected (e.g., `case_612` rejected `"starting monthly price"` because `"price"` is in `specialists.py:99` banlist), degrading to `"around the required subject in the cited creative"`.
- **Recommended Fix:** Differentiate static image vs video copy in `design.py` (omit `"duration"` and `"wording"` unless applicable; propose framing/crop/backdrop-separation wording instead of contrast on white stills) and remove false-positive cue banlist blocks like `"price"` when it appears verbatim in the signed placement rule.

#### F5 · [MEDIUM — CLIENT-FACING POLISH] Raw Apple Vision OCR Garble Leaks Into 7 Output Rows
- **Where:** `creative_recommendations_json` and `comparisons_json` across 7 scored cases (`case_86, 138, 397, 426, 513, 642, 643`).
- **Exact Examples Verified in Frozen `runs/output.csv`:**
  - `case_642` & `case_643`: `"Create a paymeet link / + Add recom / Require cuitoeners so peovide a phone cumber C"`
  - `case_138` & `case_426`: `"ecker / Scan OR code. Max 1 bar a mobil"`
  - `case_86` & `case_397`: `"id cranel creese flog / SILE"`
  - `case_513`: `"tearamiou / teáramion"`
- **Recommended Fix:** Filter or truncate raw OCR evidence excerpts to high-confidence / matched lines, or summarize observed visual cues cleanly without dumping garbled fragments into client-facing JSON.

#### F6 · [MEDIUM — SCHEMA PARITY] Ineligible Scopes & Unrounded Floats in `decision_metrics_json` vs `sample_output.csv`
- **Evidence:**
  - **332 / 500 rows** in `runs/output.csv` include `eligible=0` scopes inside `decision_metrics_json` (without an `eligible` flag), whereas official `dataset/sample_output.csv` includes **0 / 37** ineligible scopes.
  - **494 / 500 rows** contain 5–16 decimal unrounded floats (e.g., `6.666666666666667`, `0.9900990099009901`), and **500 / 500** format `unallocated_budget_usd` with trailing `.0` (`0.0`, `140.0`), whereas `sample_output.csv` uses 2-decimal rounding and integer-formatted whole dollars.
- **Risk Note:** Low risk if automated grader parses floats and indexes eligible `(ad_id, scope_id)` keys; medium risk if grader checks exact array lengths or formatting parity. Caution: changing this modifies all 500 rows and requires full re-verification of all 69 tests + 8,963 mutations.

#### F7 · [MEDIUM — RATIONALE COMPLETENESS] `case_52` Rationale Omits Runner-Up `ad_167` & Contaminated Refill `delivery_623`
- **Where:** `orchestrate-campaign-agent/code/explanation.py` (`alternatives()`).
- **Evidence:** Whenever `evidence["comparisons"]` is non-empty, `alternatives()` skips runner-up commentary. Thus `case_52`'s `rationale` mentions only booking `$150` on `ad_71` with the top-76% crop and never mentions runner-up `ad_167` or the contaminated refill `delivery_623` (forcing readers into `comparisons_json`). Minor note: `$8.805` also rounds to `$8.80` via Python banker's rounding.

#### F8 · [MEDIUM — CAUSAL CONSERVATISM] 7 Clean Multi-Delivery A/B Tests Flagged Non-Random
- **Where:** `case_107, 161, 355, 412, 449, 457, 565`.
- **Evidence:** `assignment_method` states *"preassigned on the same roster, with disjoint subjects"* / *"assignment roster passed deduplication"* without the literal word `"random"`. `comparisons.py` therefore emits *"The records do not establish random assignment. Treat this comparison as descriptive."*
- **Nuance:** Technically defensible conservatism (disjoint preassignment does not prove randomization), especially in an interview, but note that `case_457` is the clean pooled counterpart to contaminated `case_52`.

#### F9 · [MEDIUM — MINOR PROSE & DOC ACCURACY] `case_429` Phrasing, `case_371` Qwen3 Drift & Guide Commit Stamp
- `README.md:78` describe `case_429` as *"Meet the 94% first-attempt floor and verify zero live-mode misroutes"* — imprecise because `ad_107` (`0/318`) and `ad_108` (`0/435`) **already** verified zero live-mode misroutes; *only* the 94% first-attempt floor failed (93% and 92%). (CSV rationale itself is correct.)
- `case_371` (Renault Kangoo E-Tech commercial van for small-fleet business owners): Qwen3 hypothesis reads *"may prime **commuters** to view it as a viable work solution"* — slight B2B-to-commuter semantic drift.

---

## 4. Complete 22-Family Edge-Case Matrix (500 Scored Requests)

| # | Edge-Case Family | Anchor Cases / Scope | Solution | Evaluator | Presentation | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Cutoff date filtering (`as_of`) | All 500 · `case_58` | PASS | PASS | COVERED | Ignores post-cutoff reconciliations |
| 2 | Signed 7-day reconciliation vs rolling 14-day dashboard | `case_164` vs `323` | PASS | PASS | COVERED | Uses signed household count |
| 3 | Reopened pending audit superseding settled audit | `case_189` (`2517` vs `2518`) | PASS | PASS | **MISSING** | Add to interview anchors |
| 4 | Multi-report ordering by `reported_on` vs `report_id` | `case_209`, `380` | PASS | PASS | **MISSING** | Sorts by effective date |
| 5 | Settled zero (`0`) vs pending (`null`) conditional gate | `case_55` vs `210` | PASS | PASS | COVERED | Properly distinguished |
| 6 | Worst-case pending error bounds + Spanish language | `case_642` (0–2%) vs `643` (1–3%) | **PARTIAL** | **BLIND** | COVERED* | Bounds exact; **Spanish + `es-US` missed** |
| 7 | Shared multi-ad spend caps (dated revisions) | 9 cases · `case_82, 207, 523` | PASS | PASS | COVERED | All 9 verified exact |
| 8 | Discrete indivisible blocks (`max_confirmed_outcomes`) | 10 cases · `case_54, 63` | PASS | PASS | **MISSING** | `case_54` ($150→11 beats $71→7) omitted from guide |
| 9 | `floor()` discrete outcome projection rounding | `case_59` (28.998 → 28) | PASS | PASS | COVERED | Prevents fractional inflation |
| 10 | Combinatorial menu knapsack + market ceiling | `case_293` vs `442` | PASS | PASS | COVERED | Flagship paired example |
| 11 | Full holds (zero admissible placements) | 4 cases · `429, 470, 513, 639` | PASS | PASS | COVERED* | Fix `case_429` README phrasing |
| 12 | Minimum confirmed outcomes gate | 40 cases · `case_43` | PASS | PASS | **MISSING** | Absent from guide & flashcards |
| 13 | Planning-deck misattribution & ineligible scopes | 34 deck · 332 inelig · `case_37` | **SCHEMA** | PASS | **MISSING** | Never funded, but in `decision_metrics_json` |
| 14 | Visual placement clearance (video & static) | 12 cases · `71/192, 409, 513` | PASS | PASS | COVERED | 100% eye-verified match |
| 15 | Multimodal trafficking handoff & follow-up tests | 30 cases · `86, 93, 454, 588, 612` | **PARTIAL** | **WEAK** | COVERED | Allocations exact; **25 awkward `cue prominence` tests** |
| 16 | Amul Nashik storefront crop vs production lock | 4 cases · `52, 638, 639` | PASS | PASS | COVERED | Top-76% crop vs locked render |
| 17 | Gallery cover order & dual-element copy rules | `case_303`, `326` | PASS | PASS | COVERED | Hardened in `cffa79f` |
| 18 | Multi-delivery pooling vs contaminated refill | `case_52, 161, 219, 457, 638` | **MINOR** | PASS | COVERED | `case_52` rationale omits `ad_167`; 7 non-random flags |
| 19 | Single-variable vs confounded A/B attribution | `case_640` vs `641` | PASS | PASS | COVERED | Telugu vs Telugu+CTA |
| 20 | Priced tests: budget, clearance date & accelerated slots | 20 cases · `138/426, 433/459, 122/446` | PASS | PASS | COVERED | 12/20 fit budget; 3/6 schedules pass date & roster |
| 21 | Peer context guardrails & net-new creative brief | 20 peer · `68, 275, 384` | PASS | PASS | **PARTIAL** | `case_275` (`ad_variant_id: null`) missing from guide |
| 22 | Deterministic replay & whole-run trace integrity | 500/500 · `trace_integrity.py` | PASS | PASS | COVERED | Byte-identical including reversed trace order |

---

## 5. Presentation & Dashboard Review Summary

- **Portable Viewer (`dashboard/`):** Clean, dependency-free loopback server bundled inside `code.zip`; reads archived `evaluation/scored_traces.jsonl` directly, supports HTTP Range video streaming, deep links, guided case pairs, and all five review views.
- **Verification Discipline:** Consistent metrics across `README.md`, `dashboard/`, and `docs/PROJECT_STATE.md` (`40,467` text tokens on Dec 12 freeze; updated to `41,057` on Dec 13).
- **Technical Documentation Follow-Ups Identified:** Clarify `case_429` guardrail wording in `README.md` (both Stripe arms already had `0` live-mode misroutes), add an explicit neuro-symbolic architectural rationale explaining model perception vs. deterministic financial accounting, and surface additional edge-case controls (`case_54`, `case_189`, `case_43`, `case_275`).

## 6. Prioritized Technical Action Plan

### Tier 1 — Mandatory Before Submission
1. **Replace stale `hackerrank-orchestrate-december26/{code.zip,output.csv}`** with either the verified frozen release (`runs/guide-check/release/`) or a freshly verified rebuild after approved Tier-2 fixes.
2. **Create `hackerrank-orchestrate-december26/chat_transcript.zip`** containing updated `log.txt` + exported `agent-trace.zip` directly at archive root (`python3 -m zipfile -c chat_transcript.zip log.txt agent-trace.zip`), and verify with `python3 -m zipfile -l chat_transcript.zip`.
3. **Upload all three files** (`code.zip`, `output.csv`, `chat_transcript.zip`) and confirm 500 data rows, clean schema, and zero secrets/warnings.

### Tier 2 — High-ROI Surgical Fixes (~20–30 min if approved by integrator)
4. **Fix F2 (Spanish + `es-US` in `case_642`/`643`)** in `code/comparisons.py` and `code/evaluation/comparisons.py` + add regression test.
5. **Fix F4 (static-JPG `"duration"` template & `case_612` cue banlist)** in `code/design.py` and `code/specialists.py`.
6. **Fix F3 & F9 (`README.md`)**: correct `case_429` phrasing and add the deterministic-vs-ML architectural defense paragraph.
7. Re-run full verification gate (`unittest` 69+, `evaluation/main.py` 500/500 & 37/37, `check_budgets.py` 500/500, replay byte-identity, `scripts/package.py`, `check_dashboard.py`, the local guide builder) before promoting new artifacts.

### Tier 3 — Optional / Defer If Tight on Time
8. Clean the 7 OCR garble snippets (F5) and `case_52` rationale runner-up omission (F7).
9. Leave `decision_metrics_json` ineligible-scope filtering / float rounding (F6) untouched if time is tight (touches all 500 rows and requires re-verifying all 8,963 mutation tests).
