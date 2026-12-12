# Independent review of the campaign allocation agent

**Reviewer brief for Claude Opus or another independent model** · HackerRank Orchestrate, December 2026 · [Are the Campaigns Working?](https://www.hackerrank.com/contests/hackerrank-orchestrate-december26/challenges/are-the-campaigns-working)

This brief describes the review at `c2a5ec0`. For the follow-up, use [the current handoffs](review/NEXT_PASS.md) and [project record](docs/PROJECT_STATE.md).

## Start here

Review the current implementation. Find the most consequential ways it could make a wrong booking, miss a client requirement, or accept an unsupported explanation. Tell the owner which decisions to keep, which to change and how to prove the changes work. **Report first. Leave the solution and generated answers untouched.** Do not upload, submit, push, start paid inference or prepare the interview. Leave transcript export, redaction and packaging for a separate task.

Read the official `AGENTS.md` first and follow its active-session recording instructions in the shared challenge log. Keep that log out of the review evidence. Use the provider and model actually running. Keep challenge files local to the approved review environment.

**Protect the independence of the review.** Start with the contract and raw examples. Write down an expected decision for at least one case in each priority group before opening the generated plan. Read our research, prior review and [existing evaluator probes](review/COUNTEREXAMPLES.md) only after your first findings. Carry on autonomously through the core passes below. Return a partial report if context is tight.

## Locate the two repositories

Run commands from `orchestrate-campaign-agent/`. The code under review is the private implementation at `8bef5df`. The review kit is a later addition. Record the actual HEAD and check for subsequent source changes. The official checkout is `../hackerrank-orchestrate-december26/` on `solution`, reviewed at `44cc3a7`. Its `code/` contains starter scaffolding.

```sh
git status --short --branch
git rev-parse HEAD
git diff --stat 8bef5df -- code tests requirements.txt
git -C ../hackerrank-orchestrate-december26 rev-parse HEAD
git ls-files
```

| Location | Purpose |
| --- | --- |
| Official `AGENTS.md`, `problem_statement.md`, `dataset/output_json.md`, `README.md` | Read in this order. Extract required behavior, schema, evidence obligations and permitted uncertainty. |
| Official `dataset/` | Authoritative requests, worked examples, briefs, eight SQLite databases and media. The implementation's local `dataset` symlink points here. Ignore the loose CSV in the parent folder. |
| [Implementation README](README.md), [entry point](code/main.py) | Read after deriving the task's acceptance criteria. Follow `load_pairs → analyze → plan → commission → evaluate → write_run` and inspect the steps between calls. |
| `runs/sample.json` and `runs/scored.json` | Local answers, retrieved records, checks and language calls. Select individual records programmatically. |
| `runs/evaluation/scored_traces.jsonl`, `evaluation.md` and `usage_report.md` under `runs/evaluation/` | One trace and one verdict per scored request, plus aggregate usage. Do not paste a full run into context. |
| `runs/output.csv` | Agent output. The official checkout's root `output.csv` is the prepared copy. `dataset/output.csv` contains only the contract header. |

**GitHub-only checkout.** Data, generated answers and traces are deliberately untracked. Use the [official starter at the reviewed revision](https://github.com/interviewstreet/hackerrank-orchestrate-december26/tree/44cc3a7d4938176de59dc28420d9ce95839f380a) if the data is missing. Pass `--dataset /path/to/dataset` to commands when necessary. If the current artifacts are unavailable, complete the source and input audit, identify checks you could not run and avoid scoring claims. Earlier `runs/review-*`, `pilot`, `trial` and `baseline` directories are historical.

## Pass 1 · Contract and architecture

Use roughly one third of the review budget. Read the contract before the implementation. Build a short matrix linking each obligation to the responsible module, source of truth, evaluator check and a possible failure. Inspect repository structure and tests before spending tokens on the website, screenshots or images.

| Decision | Follow the data | Question to challenge |
| --- | --- | --- |
| Brief and dated evidence | [evidence.py](code/evidence.py) → [metrics.py](code/metrics.py) | Can a future publication, wrong cohort, superseded limit, unresolved count or mismatched definition change spend? What actually depends on the brief? |
| Money | [bookings.py](code/bookings.py) → [explanation.py](code/explanation.py) | Is the objective correct for each booking type? Can a feasible combination beat the chosen one? Which rule binds the last dollar? |
| Creative eligibility | [creative.py](code/creative.py), [placement.py](code/placement.py), [inspect_media.swift](code/inspect_media.swift) | What happens with ambiguous, missing or conflicting observations? Can a relative match be mistaken for clearance? Start with code and records. |
| Comparisons and proposals | [comparisons.py](code/comparisons.py), [design.py](code/design.py), [trials.py](code/trials.py) | Does the evidence support pooling or causal credit? Is the proposed arm executable on the approved asset? Can results settle on time? |
| Model responsibilities | [specialists.py](code/specialists.py), [main.py](code/main.py), [reports.py](code/reports.py) | Which decisions change through perception or language generation? What is cached, rejected or silently replaced? Can one model's errors recur in its reviewer? |
| Independent audit | [evaluation entry point](code/evaluation/main.py), [sources](code/evaluation/sources.py), [decision](code/evaluation/decision.py), [comparisons](code/evaluation/comparisons.py), [content](code/evaluation/content.py), [negative tests](tests/check_evaluator.py) | Which checks rederive facts and which trust the planner? Could a wrong answer pass with internally consistent fields? |

The live challenge calls for an agent and evaluator and warns about purely deterministic or regex-based solutions and hardcoded answers. Inspect for brittle wording dependencies, hidden label leakage, shared assumptions and actual model contribution. Distinguish legitimate contract rules from memorized answers. Recommend more agents only if a measurable failure warrants another role. Include one simpler architecture and the trade-off in coverage, reproducibility, latency or cost.

## Pass 2 · Independently check decisions and tests

Spend about another third here. Recalculate from original data before looking at recorded verdicts. Use scripts across all 37 examples and 500 scored requests. Read a few full records, then summarize by failure type. Compare against worked plans on the fields they actually specify. Check units, status, nulls, totals, comparisons, evidence and the substance of the client answer separately.

**Small source slices.** [inspect_cases.py](review/inspect_cases.py) uses the standard library and read-only SQLite. It imports no solution logic. It exposes raw histories including later records. Apply the cutoff yourself. Its joins are a convenience, so verify disputed rows directly in SQLite, including missing deliveries or cross-scope assignments.

```sh
python3 -B review/inspect_cases.py 293 442
python3 -B review/inspect_cases.py 442 --view ledger
python3 -B review/inspect_cases.py 442 --view history
python3 -B review/inspect_cases.py 433 --view terms
python3 -B review/inspect_cases.py 219 --view arms
python3 -B review/inspect_cases.py 391 --view segments
```

Write the admissible candidates, objective calculation, secondary numerator and denominator, binding constraints, remaining budget, uncertainty and evidence IDs. For fixed choices, enumerate the legal combinations independently. For divisible budgets, test whether historical efficiency and overlapping caps justify the greedy order. Look for counterexamples using the same inputs with one term changed in memory.

| High-value group | Start with these case numbers |
| --- | --- |
| Whole bookings, contribution and constrained bundles | 36, 59, 293, 442 |
| Dated reports, shared limits, pending versus zero, worst-case guardrails | 164, 189, 82, 55, 210, 642, 643 |
| Assignment, incomplete results, translations and co-varying attributes | 52, 58, 219, 388, 640, 641 |
| Quoted trials, inventory and reporting deadlines | 426, 433 and worked examples 636, 637 |
| Approval changes, creative restrictions and proposed edits | 71, 192, 207, 241, 579, 638, 639 |

Pick at least two additional cases yourself, including one control you expect to pass. Record the selection rule. For each defect, search for the same failure pattern across the full run. Distinguish verified affected IDs from cases that merely warrant review.

## Pass 3 · Competitors, industry evidence and decision quality

This is core work. Reserve roughly a quarter of the budget. Start with [peer retrieval](code/evidence.py), `peer_context` in [comparisons.py](code/comparisons.py), `_peer_hypothesis` in [creative.py](code/creative.py), `targeted_change` in [design.py](code/design.py) and `benchmark_evidence` in [the evaluator](code/evaluation/sources.py).

```sh
python3 -B review/inspect_cases.py 68 384
python3 -B review/inspect_cases.py 68 --view ledger --peers
python3 -B review/inspect_cases.py 68 --view history --delivery delivery_1977 --delivery delivery_1974
python3 -B review/inspect_cases.py 190 --view ledger --peers
python3 -B review/inspect_cases.py 275 --view copy --peers
```

Start with Nike and New Balance (68, 384), CHAGEE and Gong cha Vietnam (190, 193), and Renault and Ford Pro UK (275, 371). Use worked example 33 for calibration. Extend the audit across the remaining pairs with compact queries.

| Client and peer | Scored requests |
| --- | --- |
| Flipkart and Meesho | 72, 331 |
| JBL and Anker soundcore | 106, 359 |
| Target and Best Buy | 131, 494 |
| Cadbury and Lindt | 160, 229 |
| Stripe and Square | 170, 300 |
| Samsung and Google Pixel | 176, 283 |
| Starbucks and Dunkin’ | 377, 601 |

1. Identify the owner of each named extract using `ads.ad_source` and `brand`. Check which record was chosen when multiple peer deliveries exist. Peer scopes can have a null case ID. Ask whether ordering the same rows differently would change the answer.
2. Recompute the numerator, denominator and window. Compare geography, audience, language, device, placement, product, offer, objective, qualifying event and reporting maturity. Decide which comparisons are defensible at each funnel stage.
3. Separate the use of evidence for a creative idea, a descriptive benchmark and a funding decision. Identify one detail worth testing, one claim that cannot transfer and the client evidence required to switch. Check whether the funded placements change when only the peer result changes.
4. Read [methods.md](code/methods.md) after your source analysis. Trace its seven references to an actual rule, test design, interpretation or limitation. Identify any claim the code fails to implement. Explain what changes if the external example is removed. Quantify only effects supported by this campaign's data.

Produce a compact table with client and peer, evidence IDs, admissible use, material mismatch, effect on today's spend and next test. Flag uncertainty where a visual needs confirmation.

## Compare your predictions with the agent

Now consult selected plans and run the existing checks. Commands use the standard library, local observations and a fresh temporary directory. Keep the canonical run unchanged. In a shell supporting `pipefail`, use the following commands.

```sh
set -o pipefail
python3 -B review/inspect_cases.py 293 442 --view plan --field allocations_json --field unallocated_budget_usd
python3 -B review/inspect_cases.py 636 --view worked --field comparisons_json
python3 -B review/inspect_cases.py 636 --view plan --field comparisons_json
python3 -B code/evaluation/main.py runs/sample.json --worked-samples | grep -v ': pass$'
python3 -B code/evaluation/main.py runs/evaluation/scored_traces.jsonl | grep -v ': pass$'
python3 -B tests/check_evaluator.py runs/scored.json
review_dir="$(mktemp -d)"
python3 -B code/main.py --scored --replay runs/evaluation/scored_traces.jsonl --run-dir "$review_dir"
cmp runs/output.csv "$review_dir/output.csv"
```

Reproduction tests consistency. Establish correctness independently. Design at least three previously untested mutations in memory, including one that falsifies a claim while preserving the numbers. Then read [the late-stage probes](review/COUNTEREXAMPLES.md) and attempt to reproduce or refute them. Report false positives and false negatives separately.

## Optional pass · Only where another source could change a finding

Use remaining context on specific unresolved questions. For media, inspect the named asset and served windows only, starting with 391, 638 and 639 if warranted. Compare source pixels and original timestamps with recorded observations. For web research, open a primary source linked from `methods.md` if the interpretation is disputed. Cite the precise claim, limits and resulting decision. Defer a general website walkthrough, dashboard aesthetics, external benchmarks and full live model runs.

## Return a decision-ready report

Return the report in chat. If file access is available, also save it as `../PEER_REVIEW_FINDINGS.md` beside the two repositories, preserving any prior review. Use a new filename if needed. Do not modify implementation, data, outputs or Git history.

- **Verdict and coverage.** Give the three highest-impact findings, or say which areas survived scrutiny. List what ran, what was sampled and what remains unverified.
- **Each finding.** Give severity, confidence, affected cases, source IDs, file and function, expected versus actual behavior, minimal reproduction, impact on money or claims, and a regression test. Label demonstrated defects, risks and subjective preferences separately.
- **Industry analysis.** Include the peer matrix and a short assessment of which external sources influence real decisions.
- **Roadmap.** Prioritize fixes by client impact, frequency, effort and regression risk. For each, name the owner module and acceptance test. Identify decisions worth preserving. End with a recommended next implementation pass and a clear stopping condition.

If short on tokens, return the strongest reproducible finding, the peer comparison you checked, unresolved risks and the exact next command. Never infer an official score from internal checks.
