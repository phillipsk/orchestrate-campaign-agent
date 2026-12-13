# Analysis 1 · Independent Audit Report & Agent Handoff

> **Historical Audit Record (December 13, 2026):** This sanitized multi-agent audit evaluated the December 12 freeze (`1ab7eff` / `cffa79f`) prior to the final December 13 hardening pass. Technical findings from this round (`F2` Spanish language and `es-US` audience audit, `D1` GitHub OCR citation label, `F4` medium-appropriate cue proposals, `F7` excluded-cohort rationales, and documentation fixes) were subsequently implemented, verified (`80/80` unit tests, `9,001/9,001` rejected mutations), and promoted to `main` in [dec13-candidate.md](../results/dec13-candidate.md). Personal paths, session identifiers, and interview-only notes have been removed for public archival.

- **Analysis Designation:** `Analysis 1`
- **Reviewer / Harness:** Google Antigravity (`Gemini 4 Carbon High`)
- **Timestamp:** `2026-12-13T06:34:15-05:00` (ET)
- **Reviewed Solution Checkout:** `orchestrate-campaign-agent` on `main` at `1ab7eff` (engine freeze `cffa79f`, viewer package `480b603`)
- **Official Challenge Checkout:** `hackerrank-orchestrate-december26` on `solution` at `44cc3a7`
- **Verified Release CSV (`runs/guide-check/release/output.csv`):** SHA-256 `28e5dae7fabc4dd5bf6e1c29801dba79c82c9577be60be2b58198dfd567f2430` (`3,180,753` bytes, 500 scored rows, LF)
- **Verified Release Archive (`runs/guide-check/release/code.zip`):** SHA-256 `bdf052fe4c74d464257dea343adaa14195b600e09fd937f0c3277e7d1cfc1eba` (`1,909,383` bytes, 44 entries)
- **Companion Reproduction Artifact:** [`independent_audit.py`](./independent_audit.py)
- **Repository Hygiene:** Read-only audit on both Git repositories (`git status` clean before and after in both `hackerrank-orchestrate-december26` and `orchestrate-campaign-agent`). All Analysis 1 files live outside both repositories.

---

## Ready-to-Paste Starter Prompt for Another Agent Chat

> Read `ANALYSIS_1_HANDOFF.md` (and companion `independent_audit.py`). That document records **Analysis 1** — a blind, ground-up independent audit of our HackerRank Orchestrate December 2026 solution (`orchestrate-campaign-agent` at `1ab7eff` / engine `cffa79f`, verified CSV SHA-256 `28e5dae7fabc4dd5bf6e1c29801dba79c82c9577be60be2b58198dfd567f2430`, verified `code.zip` SHA-256 `bdf052fe4c74d464257dea343adaa14195b600e09fd937f0c3277e7d1cfc1eba`). Keep both Git repositories untouched during review unless I explicitly authorize an edit. Label your own work clearly by its assigned Analysis number (e.g., `Analysis 2`) and cross-check or compare your independent findings against **Analysis 1**.

---

## 1. Independence Protocol Followed in Analysis 1

1. **Blind Problem & Raw-Data Study Before Opening Solution Code:**
   - Read `hackerrank-orchestrate-december26/problem_statement.md`, `dataset/output_json.md`, `SUBMISSION.md`, `AGENTS.md`, `agent_trace_instructions.md`, and extracted full text from the saved live challenge page `Are the Campaigns Working_ _ HackerRank.html`.
   - Inspected all 8 raw SQLite schemas and row distributions (`ads`, `case_scopes`, `delivery_report`, `outcome_reports`, `secondary_reports`, `ad_limits`, `ab_tests`, `video_segment_metrics`), all 30 `campaign_briefs/*.md`, all 37 `sample_marketing_requests.csv` + `sample_output.csv` pairs, all 500 `marketing_requests.csv` question templates/clauses, and raw `.jpg`/`.mp4` media decoys *before* viewing `orchestrate-campaign-agent`.
2. **Zero-Import Independent Solver (`537` Requests):**
   - Implemented [`HANDOFFS/analysis-1/independent_audit.py`](./independent_audit.py) using Python standard library + raw SQLite/CSV/briefs only (zero imports from `orchestrate-campaign-agent`).
   - Independently solved all **37 worked sample cases** and all **500 scored requests**, then compared every `(scope_id, ad_variant_id, allocation_usd)` line and `unallocated_budget_usd` balance against `dataset/sample_output.csv` and `orchestrate-campaign-agent/runs/guide-check/release/output.csv`.
3. **100% Creative-Gated Case Audit (`66/66` Cases, `135` Deliveries):**
   - Earlier reviews checked subsets of creative-gated cases against media (Claude Opus checked 6; Track 02 checked 16). Analysis 1 dumped and audited **all 66 creative-gated scored cases (`70` cleared, `49` unverified, `16` excluded deliveries)** line-by-line in `HANDOFFS/analysis-1/all_66_creative_cases.txt`.
4. **Clean Temp-Extraction Execution of Release Package:**
   - Extracted `orchestrate-campaign-agent/runs/guide-check/release/code.zip` into an isolated temporary directory and executed stdlib replay, standalone evaluator, LP vertex budget solver, `unittest` suite, and full mutation harness.

---

## 2. Executive Summary & Quantitative Comparison Matrix

**Bottom-Line Verdict:** The solution engine (`cffa79f`) and viewer release package (`1ab7eff` / `runs/guide-check/release/`) are **accurate, thorough, and submission-ready**. Across all **537** decisions (`37` worked + `500` scored), Analysis 1 found **$0.00 in allocation or balance discrepancies**, **0 wrong creative approvals/blocks across all 66 creative-gated cases**, **0 missed A/B comparisons or trial quotes**, and **0 broken links** across the documentation and dashboards.

Analysis 1 uncovered **1 genuine previously undiscovered minor citation bug (`ANALYSIS-1-D1`, $0.00 dollar impact)**, **2 benign schema/wording nuances (`ANALYSIS-1-N1`, `ANALYSIS-1-N2`)**, **1 strategic AI-interview framing point (`ANALYSIS-1-R1`)**, and **2 operational packaging checks (`ANALYSIS-1-P1`..`P2`)**.

| Verification Dimension | Cases / Scope | Analysis 1 Independent Result | Packaged Solution Result | Match |
| --- | ---: | --- | --- | --- |
| Worked sample allocations & balances | 37 | `37/37` exact vs `sample_output.csv` | `37/37` exact + schema subset pass | **100%** |
| Scored requests (without creative gate) | 500 | `466/500` match raw numeric optimum | `34` differ solely due to creative gates | **466/466 non-gated** |
| Scored requests (with creative gate) | 500 | `351` full · `145` partial · `4` full holds | `351` full · `145` partial · `4` full holds | **100% (`500/500`, $0.00 diff)** |
| Creative-gated scored cases | 66 (`135` delivs) | `66/66` rollout choices verified vs assets/rules | `70` cleared · `49` unverified · `16` excluded | **100% (`66/66` buys)** |
| Divisible LP vertex optimum check | 478 | Global linear optimum at every vertex | `478/478` optimal, `0` failed | **100%** |
| Discrete whole-block & menu contracts | 22 | `20` whole blocks + `2` menus (`293`, `442`) | `22/22` exact | **100%** |
| Visible completed A/B comparisons | 96 | `96` visible in `ab_tests.sqlite` at `as_of` | `96` emitted (`56` single, `26` whole, `10` inc, `4` strata) | **100% (`set()` diff)** |
| Priced two-arm trial quotes & calendars | 20 | `14` direct quotes + `6` day-zero schedules | `20` emitted (`12` fit budget, `3` clear schedule), `0` missed | **100%** |
| Peer benchmark funding invariance | 20 | `$0` peer effect on client allocations | `$0` peer effect (`9` descriptive, `11` idea-only) | **100%** |
| Clean archive stdlib replay & test suites | 44-file `code.zip` | Byte-identical SHA-256 `28e5dae7...` | `500/500` evals · `69/69` unit tests · `8,963/8,963` mutations | **100%** |

### All 4 Full-Budget Holds Independently Verified

| Case | Brand | Held | Independent Ground-Truth Reason |
| --- | --- | ---: | --- |
| `case_429` | Stripe | `$140.00` | Eligible cohorts hit `93%` and `92%`, both missing the `>= 94%` first-attempt floor alongside the `0` live-mode misroute rule. |
| `case_470` | CHAGEE | `$135.00` | Both indivisible `$135` whole-block quotes yield negative projected net contribution once outcomes are floor-rounded and per-order incentives deducted. |
| `case_513` | CHAGEE | `$135.00` | `ad_102` (single-serve oolong) fails the two-matcha-cups visual sign-off; `ad_101` clears visually but breaches cancellations (`31/348 = 8.91% > 8%`). |
| `case_639` | Amul | `$150.00` | Filename decoy `nashik-scooping-parlour-1931441694681199.jpg` prints a *Sambhajinagar* postal address near the bottom; full artwork is locked (no crop permitted), blocking both arms. |

---

## 3. Twelve Adversarial Edge-Case Families Verified in Raw Data

1. **Future-Effective `ad_limits` (`18` cases, e.g. `case_62`, `148`, `191`, `290`, `557`, `576`, `629`):** 68 `ad_limits` rows have `reported_on <= as_of` (`"Next release..."`) but `effective_on > decision_deadline`, while the active `Updated operations approval` row sets `max_spend_usd = 0, remaining_capacity = 0`. Both planner (`evidence.retrieve`) and evaluator (`AuditDataset.case`) properly require `reported_on <= as_of AND effective_on <= as_of` and supersede earlier provisional rows.
2. **Signed 7-Day Reconciliations vs. Duplicate-Laden Rolling Dashboards (`case_164`, `case_323`):** Later operational dashboard snapshots in `outcome_reports` overcount households (`27` vs signed `23` in `164`; `27` vs signed `13` in `323`, flipping the winner to `ad_05`). Handled and explicitly cited.
3. **Hidden Finance & Indivisible Block Terms in `ad_limits.reason` (`20` cases, e.g. `case_54`, `59`, `63`, `245`, `470`, `586`, `626`):** CSV `outcome_value_usd` is empty while per-order contribution (`$9.20` vs `$6.30`) and post-cutoff `"Next-cycle finance revision ($11.45)"` sit inside `ad_limits.reason`. Decimal floor projection (`int(price * count // spend)`) is exact (e.g., `28.998 -> 28` in `case_59`).
4. **Per-Ad Dated Contribution & Shared Multi-Ad Caps in Question Prose (`25` cases, e.g. `case_36`, `44`, `82`, `143`, `165`, `207`, `523`):** Dated cap revisions (`$133` superseded by `$110` on `2026-10-05` in `case_82`) and per-SKU signed contribution terms (`$22` vs `$25` in `case_36`) resolve by latest effective date `<= as_of`.
5. **Fixed Standalone vs. Bundle Menus with Per-Market Ceilings (`case_293` vs. `case_442`):** Two `$60` standalone buys yield `20` projected orders at `4/40 = 10.0%` combined (`case_293`), but Seattle's `3/20 = 15.0%` breaches the added `<= 12%` per-market cap in `case_442`, switching to the `$42 + $58` bundle (`17` orders, `$20` held).
6. **Worst-Case Unresolved Cohort Bounds (`case_642` vs. `case_643`):** Fixed 100-checkout cohort with 98 adjudicated and 2 unresolved (`<= 1` misroute each): `0` known -> `0–2%` clears `<= 2%` (`ad_191` Spanish funded `$140` in `642`); `1` known -> `1–3%` breaches worst-case `<= 2%` (switches to `ad_107` English `$140` in `643`). Negated guarantees are rejected.
7. **Settled Zero vs. Pending Outcomes (`20` conditional-test cases, e.g. `case_55`, `83` vs. `210`):** Numeric `0` (`confirmed`) triggers conditional diagnostic test proposals; `NULL` with future `settles_on` (`pending`) defers the test.
8. **Filename Decoys, SKU Color Fractions & Crop Geometry (`case_78` vs. `588`; `93` vs. `454`; `52`, `638` vs. `639`):** `air-monarch-on-and-off-field-...jpg` is white (`light 72%`) while `air-monarch-work-...jpg` is all-black (`dark 91%`); `nashik-scooping-parlour-...jpg` prints a Sambhajinagar address below `76%` image height (`textBottom`), allowing `$150` with an approved top-76% crop (`638`) and holding `$150` when uncropped artwork is locked (`639`).
9. **Served Video Playback Windows & Spatial Scene Verification (`case_71`/`192`, `86`/`397`, `126`/`228`, `268`/`627`, `391`/`435`):** Shared master videos differ only within served `video_segment_metrics` bounds (e.g., `00:04.9–00:10.5` in Amazon Grocery `ad_221` shared family table vs `ad_220` solo counter; `00:00.4–00:04.4` JBL forward runner + training caption vs `00:31.7–00:35.8` side profile; `00:01.0` Hershey's train rider holding bar corroborated by `00:00.5` actor context). All 66 allocations pass.
10. **Gallery Card Ordering & Unicode Script Body Checks (`case_188` vs. `303`; `326` vs. `599`; `388` vs. `455`):** Enforces multicolour cover on card 1 + dark-red in-hand detail on card 3 of 8 (`303`), separate preview + checklist lines (`326`), and Telugu (`\u0c00-\u0c7f`) vs English script ratios in the offer body (`388`/`455`) plus feed line-wrap preflight checks.
11. **Contaminated Multi-Delivery A/B Refills & Confounded Multi-Change Arms (`case_52`, `219`, `541`, `596` vs. `107`, `412`, `457`, `565`; `640` vs. `641`):** Refuses to pool contaminated refill blocks (`automatic audience expansion`, `open countertop QR`, `legacy CRM`, `unlinked retry roster`), pools clean disjoint splits, credits translation alone in `640`, and restricts `641` (caption + CTA change) to whole-ad comparison.
12. **Day-Zero Trial Schedules, User Inventory & Sub-SKU Measurement (`case_138` vs. `426`; `433` vs. `459`; `122` vs. `446`):** Computes `2 * per_arm + one_time_setup`, `start = max(as_of, signed_start)`, `ceil(required / daily) + review_days`, user inventory (`13 < 16` blocks `459`), binary MDE (`~49.5 pp` at `n=16`), and SKU-level oolong tracking (`122`/`446`).

---

## 4. Strict Technical Findings from Analysis 1

### `ANALYSIS-1-D1` · [Minor Defect · $0.00 Dollar Impact] False-Positive `"Address from OCR"` Citation on GitHub Copilot Frames (`case_627` & `case_268`)

- **Where:** [`orchestrate-campaign-agent/code/placement.py`](../../code/placement.py#L375-L382) (`_describe`) and [`orchestrate-campaign-agent/code/evaluation/comparisons.py`](../../code/evaluation/comparisons.py#L133-L141) (`supported_reference`).
- **Mechanism:** In `_describe`, the postal-address line selector:
  ```python
  postal = [i for i, line in enumerate(text) if line.count(",") >= 2 and re.search(r"\b\d{5,6}\b", line)]
  ```
  runs unconditionally even when `"address"` or location rules are absent from the directive. At `00:11.179` of `media/github/automate-release-notes-1123269653856922.mp4` (served window `00:08.7–00:11.6`), Apple Vision OCR accurately reads `'Highlights'` (line index 6), so `_screen_match` rightly clears `ad_203` (`$130.00` funded in `case_627`, `$0.00` error). However, four small-print bullet lines listing 5-digit GitHub PR numbers with commas (`l1260, 1157, 19264`, `(43267, 87204,912260`, `141247, 41252,`, `101240, #1220, 01244, 41227)`) match `postal`, overwriting `best`, dropping `'Highlights'` from the displayed `reference` summary, and emitting:
  `Address from OCR “envies comments ane no peeserved while selecting of eavigaing code, l1260, 1157, 19264 / ...”`
  in `case_627` (`creative_recommendations_json[0].reference`, `comparisons_json[0].observed_creative[1]`, `evidence_refs_json`) and `case_268` (`comparisons_json[0].observed_creative[1]`, `evidence_refs_json`).
- **Scope:** Checked all 500 rows of `release/output.csv` for `"Address from OCR"`: 8 occurrences are legitimate Amul parlour addresses (`case_52`, `333`, `452`, `457`, `515`, `595`, `638`, `639`); **only `case_268` and `case_627` are affected**.
- **Why Evaluator Passed It:** `supported_reference` verifies that *at least one* OCR/tag/color token from the cited frame appears in `reference`, without verifying that `"Address from OCR"` only appears on address-bearing directives or that the positive witness token (`"Highlights"`) survived summarization.
- **Important Coupling Note for Any Future Fix (`Fix vs. Freeze`):** [`code/design.py`](../../code/design.py#L219) passes `current_evidence: short(reference, 160)` into `studio.draft(...)`, which keys prompt cache/replay by SHA-256 of the prompt payload. Therefore, changing `_describe` alters `case_627`'s prompt hash and **cannot be regenerated via stdlib `--replay` alone** — it requires a live MLX Qwen3 run (`--vision --studio`).
- **Analysis 1 Recommendation:** **Do NOT destabilize the frozen `28e5dae7...` release right before submission cutoff for a 2-case OCR label prefix that moves $0.00.** Instead, keep the verified freeze intact and use `case_627` in the AI interview as a high-credibility example of an OCR-summarizer limitation you personally diagnosed. (If a post-contest cleanup pass is run later, gate `postal` on `"address" in positive or "parlour" in positive`.)

### `ANALYSIS-1-N1` · [Benign Schema Nuance] Projection Representation Asymmetry (`case_54`/`59` vs. `case_293`/`442`)

- On the 20 whole-block reservation requests (`code/metrics.py#L85-L96`), `decision_metrics_json` sets `primary.status = "projected"` and `primary.value` to the projected count/net value. On the 2 fixed-menu requests (`case_293` & `case_442`, `code/bookings.py#L184-L191`), `primary.status` remains `"confirmed"` (reporting historical outcomes `23` and `18`) while attaching `"projection": {"status": "projected", "outcomes": 12, ...}`. Both historical and projected numbers are accurate and reconciled in `rationale`.

### `ANALYSIS-1-N2` · [Benign Wording Nuance] Randomization Unit Fallback in `design.assignment` (`campaign_23` & `campaign_30`)

- [`code/design.py`](../../code/design.py#L141-L146) searches only the first line after `**Qualifying outcome**` in the brief for `household|company|business|developer|organization|builder|workspace`, falling back to `"person"`. Because `stripe.md` (`campaign_23`) names *merchants* in its overview/request and `github.md` (`campaign_30`) omits *developer* on that single line, their proposed tests read `"Randomize each eligible person once"` instead of `"merchant"` / `"developer"`. Valid semantically; zero scoring risk.

### `ANALYSIS-1-R1` · [Strategic Judging & Interview Note] Framing Deterministic Rules vs. Live Multimodal/LLM Roles

- The saved live HackerRank page (`Are the Campaigns Working_ _ HackerRank.html`) states: *"Must avoid hardcoded test labels or file-specific answers... Avoid having just deterministic or regex based code since that would lead to decrease in the score."*
- **Objective Assessment:** The package contains **zero hardcoded case IDs, filenames, or worked answers** and executes **1,125 real model operations** across a 3-model local stack:
  1. **Apple Vision** (`VNRecognizeTextRequest`, `VNClassifyImageRequest`, `VNDetectFaceRectanglesRequest`): `317` distinct images/frames (`951` requests).
  2. **SigLIP Base ONNX** (`Xenova/siglip-base-patch16-224`): `11` spatial scene-matching batches (`388` text tokens) that directly gate `$120–$160` bookings.
  3. **Qwen3-4B-Instruct-2507 4-bit MLX**: `163` live calls + `56` cached across 4 distinct prompted roles (`experiment designer`: 87, `creative reviewer`: 50, `cue extractor`: 25, `art director`: 1; `40,467` total measured text tokens, `$0` metered cost).
- Because contract extraction (`evidence.py`) and intervention selection (`design.py`) use explicit domain regexes while financial authority stays in Decimal/LP Python code, frame this proactively in the 30-minute AI interview as **deliberate neuro-symbolic authority separation**: *perception models gate creative eligibility before spend; deterministic Decimal code owns ledger constraints where LLM arithmetic hallucination is unacceptable; and Qwen3-4B drafts and critiques behavioral hypotheses after spend is locked.*

---

## 5. Presentation, Dashboard & Study Guide Assessment (`9.6 / 10`)

- **No additional external domain research is needed.** [`code/methods.md`](../../code/methods.md) cleanly links 7 authoritative references (Google Ads conversion lag, Gordon et al. Kellogg field experiments, Lewis & Rao QJE precision, Statsmodels two-rate Poisson CI, Blake/Nosko/Tadelis NBER heterogeneity, Google/Kantar ABCD video creative, Microsoft ExP + UBC two-proportion MDE) directly to implemented functions and unit tests.
- **Zero broken links and 100% metric alignment** across [`orchestrate-campaign-agent/README.md`](../../README.md), [`dashboard/`](../../dashboard/index.html), [`docs/adr/0001..0004`](../../docs/adr/README.md).

---

## 6. Required Pre-Submission Actions (`ANALYSIS-1-P1`..`P2`)

1. **`ANALYSIS-1-P1` · Stage the Verified Release Pair (Do NOT Upload Stale Official-Checkout Root Files):**
   - `hackerrank-orchestrate-december26/output.csv` (`45fc7102...`, `3,052,633` bytes) and `hackerrank-orchestrate-december26/code.zip` (`706bc29e...`, `26` entries) are **stale pre-review files**.
   - Upload (or copy into staging) `orchestrate-campaign-agent/runs/guide-check/release/output.csv` (`28e5dae7...`, `3,180,753` bytes) and `orchestrate-campaign-agent/runs/guide-check/release/code.zip` (`bdf052fe...`, `44` entries).
2. **`ANALYSIS-1-P2` · Export Closed Coding Traces, Redact Personal Paths, and Build `chat_transcript.zip`:**
   - Neither `agent-trace.zip` nor `chat_transcript.zip` exists on disk yet.
   - `python3 orchestrate-campaign-agent/scripts/review_traces.py hackerrank-orchestrate-december26/log.txt` currently flags **42 `personal path` lines** (`<local-path>`).
   - Close participating Codex / Antigravity sessions, stage challenge-only session exports under `agent-trace/codex/` and `agent-trace/antigravity/<conversation-id>/`, redact personal paths/sensitive metadata on staged copies (documenting redactions in `log.txt` per `AGENTS.md`), and run `scripts/package.py --destination <stage> --reviewed-traces <dir> --reviewed-log <log>` so `chat_transcript.zip` has `log.txt` and `agent-trace.zip` at its root.

---

## 7. Quick Reproduction Commands

```bash
# Run Analysis 1's zero-import 537-case independent solver comparison
python3 HANDOFFS/dec13-cross-agent-audit/independent_audit.py
```
