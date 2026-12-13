# Campaign agent working record

**December 13, 2026** · The [revised candidate](../HANDOFFS/results/dec13-candidate.md) uses the December 12 freeze as its control. It clarifies 48 explanations or test plans, retains all 500 ledgers and decision metrics, and passes 80 tests and 9,001 altered cases. Use the verification report for both file digests. Earlier entries document previous runs.

**Updated December 12, 2026.** Start with the [running context](../PROJECT_CONTEXT.md), [README](../README.md) and [latest verification](../HANDOFFS/results/06-correction-and-freeze.md). The December problem statement, JSON field guide and client records in the adjacent official checkout govern the answer. The previous review brief and [counterexamples](../review/COUNTEREXAMPLES.md) describe the earlier implementation.

## What counts as progress

For each independent request, identify the client’s qualifying outcome, the metric that could veto the booking, the latest admissible terms, the usable creative, and the evidence that would change the decision. A bigger media buy, more model calls or another clean self-evaluation alone provides no evidence of better recommendations.

| Obligation | Implementation and evidence | Control that can change the answer |
| --- | --- | --- |
| Evidence at the decision date | `evidence.retrieve` joins client scopes and delivery reports. `AuditDataset` rereads the brief and SQLite tables. | 164 vs 323, signed household counts. 58, later reconciliation. |
| Client economics | `metrics.measure` aggregates spend and qualifying counts. `guardrail` retains missing, pending and bounded evidence. | 55 vs 210, settled zero vs pending. 642 vs 643, worst-case misroutes. |
| Where and how much | `bookings.allocate` applies scope, ad, capacity and shared caps. Whole blocks and fixed menus are evaluated separately. | 82, shared ceiling. 59, floor projected counts. 293 vs 442, combined vs local limit. |
| What people saw | `placement.prepare_creative` checks shipped copy, frames, served time and applicable rules. `scenes` scores selected spatial descriptions. | 71 vs 192, opposite approvals. 409, tilted dresser. 638 vs 639, crop permission. |
| What drove the result | `comparisons.audit_arm` and `analyze_comparisons` examine assignment, comparability and simultaneous changes. | 219, contaminated refill. 640 vs 641, button change. |
| Peer evidence | `peer_context` checks audience, event definition and window. `_peer_hypothesis` cites a distinctive cue. | 68 vs 384. Multiply peer counts by ten and remove peers entirely. |
| Later test | `design.commission` identifies one intervention. `trials.assess_trial` prices it separately and checks settlement. | 138 vs 426, a one-day change. 433 vs 459, different roster. |
| Evidence for quality | `evaluation.main.evaluate`, worked comparisons, altered copies, [separate allocation solver](../review/check_budgets.py), replay. | An altered approval and booking must fail even when internally consistent. One valid conditional future action must pass. |

## Review history

| Checkpoint | What changed | Evidence and limits |
| --- | --- | --- |
| `8bef5df` implementation, `c2a5ec0` review kit | Local campaign solver, dashboard and replay. | 37 worked and 500 scored checks passed. A later reviewer still found false accepts. |
| Independent Claude review | Derived 28 predictions from sources, matched the bookings, then demonstrated fragile clearances, unchecked claims, and phrase-sensitive terms. | Preserve the original findings beside the two checkouts. Its mutation results describe risks under altered inputs. |
| December 12 follow-up | Tested paraphrases, introduced positive creative evidence, checked attribution and booking language, quantified uncertainty, compared the full ledger with an independent optimizer. | See the current [verification record](#verification-record). |
| Marketing review | Changed size-copy and model-versus-colour ordering tests, constrained language treatments to a line break, and surfaced conflicting location text. | Seven recommendations flag local address confirmation. Explicit signed crop or lock terms take precedence where supplied. |

## Disposition of the independent review

The review reproduced specific failures by changing source terms, observations or output claims on copies. It did not establish a wrong purchase among its 28 source-first predictions. These actions preserve that distinction.

| Finding | Response | How to challenge it |
| --- | --- | --- |
| F1 · Weak relative visual matches | Each restricted asset needs affirmative evidence. The evaluator rebuilds the clearance and checks the actual cited point. | Remove the caption in 71 or replace the dresser with a wood-only frame in 409. Each must hold. Check 192 as a positive control. Perception errors remain correlated. |
| F2 · Unsupported explanations | Validate attribution, peer use, signed option and dollar statements against records. | Change the prose while leaving amounts intact in 219, 641, 68 and 293. Preserve a valid conditional future recommendation. |
| F3 · Wording and special cases | Added typed, dated terms and separate evaluator checks. Qwen can select a verbatim approval phrase for design. Keep money terms explicit until model assistance demonstrates a benefit on blind examples. | Try the four families in [contract tests](../tests/test_contracts.py) and new clause orderings. New wording remains a material risk. |
| F4 · Weak sample checks | Added qualifying counts, reasons, source IDs and checks on applicable worked keys, units, values, statuses and prices. | Check all 37 examples. Then probe a rule absent from the examples, such as a shared cap. |
| F5 · Uncertainty | Report 91 approximate efficiency intervals and illustrate detectable effects for signed enrollment sizes. | Cases 71 and 433. Change the count to zero, remove a measurement or reduce daily inventory. The interval cannot grant clearance. |
| F6 · Generic peer ideas | Ground the suggestion in a distinctive quotation. Nine cases provide comparable engagement and eleven provide ideas only. | Remove peers or scale their reported outcomes tenfold. No client dollar moves across the 20 cases. |
| F7 · Parser edge cases | Retain tied legal menus, resolve effective product prices, and distinguish signed start and result dates from publication history. | Insert a future price and a historical price in 36, tie the menus in 293 and add extraneous dates to 426. Conflicting deadlines raise an explicit error. |
| F8 · Research traceability | [Methods](../code/methods.md) links each external reference to an implementation choice and a test. Removed the vendor anecdote. | An outside rate must never supply the client's forecast or booking. |

## Verification record

### Portable campaign review

December 12 · `480b603`. The audience dashboard now ships as an optional viewer in the code archive. The [README](../README.md#explore-the-dashboard) explains how to start it. An extracted copy reads the archived scored trace without replay or live inference. A local run takes precedence when it exists. The sample selector is available when a sample run exists. The server listens only on loopback. Original inputs at `dataset/` supply the creative assets.

- The [stage 06 record](../HANDOFFS/results/06-correction-and-freeze.md) identifies the historical 40-file package. The updated 44-file archive has SHA-256 `bdf052fe4c74d464257dea343adaa14195b600e09fd937f0c3277e7d1cfc1eba`. The only changes inside the archive are the README and four viewer files. The accepted CSV digest below is unchanged.
- A clean extraction replayed the CSV byte for byte with the standard library. All 500 requests, 69 focused tests, 8,963 mutations and 500 ledgers passed their checks. Two additional checkout tests in [check_dashboard.py](../review/check_dashboard.py) cover local run selection, the archived JSONL fallback and the file boundary. Run `python3 -B review/check_dashboard.py` from this checkout.
- Browser checks covered both layouts at desktop and mobile widths, the full, partial and held filters, guided cases, all five detail views, the methods dialog, deep links and local sample selection. The previous purchase and creative approval rules are unchanged.

### December 12 · Accepted implementation `cffa79f`

Four [independent reports](../HANDOFFS/README.md) and the [stage 05 recommendation](../HANDOFFS/results/05-synthesis.md) informed a single correction pass. The [stage 06 record](../HANDOFFS/results/06-correction-and-freeze.md) gives the measurements, source revisions and rollback. [ADR 0004](adr/0004-run-integrity.md) covers run validation and the order of language calls.

- New CSV SHA-256 `28e5dae7fabc4dd5bf6e1c29801dba79c82c9577be60be2b58198dfd567f2430`. Evidence or proposal wording changed in 30 plans. Every ad, scope, amount and unallocated balance matched the prior run.
- 500 scored decisions, 37 worked cases and 69 focused tests passed. All 8,963 altered plans across 61 categories failed as intended. The budget solver matched the eligible optimum in all 478 divisible cases. The other 22 use discrete terms.
- Visual inputs rose from 305 to 317. Screening drafts before model review and refining the prompts reduced live language calls from 201 to 163. Text use fell from 51,317 to 40,467 tokens. Metered inference charges remained $0.
- The pilot and final live CSVs matched. Live inference from the extracted package and replays with the original and reversed trace order reproduced the same CSV. The original data, runs, log and local package stay out of Git. The adjacent official root artifacts predate this candidate.

### Earlier control

**Accepted source checkpoint `b21e158`** with README and packaging updates following it. The official inputs came from the adjacent December checkout at `44cc3a7`. The private dashboard reads the current run from `runs/`. Source control excludes all inputs, generated answers and model traces.

- Both fresh full runs and an extracted-archive replay produced identical CSV bytes on this Mac. SHA-256 was `5b8d3bd4ce39b003d8f8cdd69b6c0071925731dde33b15bdeb2926d89c2f06e8`. This is evidence for the tested runtime only.
- Relative to the reviewed source, no ad, scope, rollout amount or balance changed in any of 500 decisions. The new qualifying count field affected all 500 metric arrays. There were 215 revised rationales, 173 creative recommendation changes, 150 reference changes and 123 comparison changes. These groups overlap.
- All 37 worked examples and all 500 scored plans passed the local checks. All 34 unit tests passed. The altered-record suite rejected 8,230 changes in 51 categories with 500 valid controls. No official score is implied.
- The revisions increased text tokens from 47,070 to 51,317, or 102.63 per request. The live run made 201 Qwen calls, 11 SigLIP batches and 915 Apple Vision requests. It reused 68 language responses. Of 26 cue extractions, 20 passed the span checks. The final plans retained 68 hypotheses. These are separate measures.


- With the same creative eligibility, 478 scored divisible plans and 37 worked examples matched the best objective in a separate exact-arithmetic vertex search. The other 22 scored plans require whole blocks or enumerated menus. That search reuses independently read facts and eligibility, so it tests the optimizer only.
- The 20 priced requests split into 14 direct quotes and six signed schedules. Twelve fit the balance. Three of the six scheduled tests fit budget, enrollment and timing. An affordable test can still lack enough observations to resolve a small effect.
- The external reviewer’s simple baseline matched all worked allocations. Regression controls for newer rule families matter more than repeating those examples. The new tests include 12 paraphrases across four decision-sensitive families.
- Open risks include unrecognized contract language, OCR and sparse frame sampling, thresholds with no general accuracy estimate, nonconstant marginal returns and correlated outcomes. The claims audit is specific to the generated report format. The model that drafts hypotheses also reviews them.

## Record the next change

Append a row for each candidate. Preserve the control run and report changes by request and by dollars within that request. Each row is a separate hypothetical decision.

| Date and revision | Hypothesis and failing case | Positive control | Difference observed | Decision and open risk |
| --- | --- | --- | --- | --- |
| Dec 12 · first integrated pass | A weak relative visual match can clear the wrong asset. | 71, 192, 409 and 513 | Absolute checks protect the original choices. The pilot also surfaced a PDF-cover parsing failure and two peer wording failures. | Fix the cue and wording, regenerate, and replay. |
| Dec 12 · `780b262`, `e291481` | Opposite word order in a proposed experiment could survive verification. | Two ordering controls and all 121 proposals | The initial corruption suite accepted two reversed orders. The revised suite rejects them and the additional controls. | Keep the order check. It recognizes the report format. |
| Dec 12 · `b21e158` | A date unrelated to test delivery can cause an erroneous launch. Store citations also quoted an irrelevant OCR fragment. | 138 vs 426, 333, 515, 595, 638 and 639 | In an altered 426 both planner and verifier had allowed a late test. The corrected date logic defers it. Store references now show the postal lines. No original dollar changed. | Accept. Next, blind review of restricted assets. Reopen only on a concrete decision or claim error. |
| Dec 12 · `cffa79f` | A claim and citation could agree while both contradicted the source. The product question, prepared controls and approval cues were ambiguous. | 86, 122, 303, 326, 374, 426, 446, 454, 455, 598, 640 and 641 | Correct proposals, verify original arm counts and signed terms, require each cue and check whole-run coverage. All 500 ledgers retained. | Freeze. Review unfamiliar terms, new assets or independently demonstrated errors. |
