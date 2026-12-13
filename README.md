# Are the campaigns working?

**Where should the next dollar go?** A campaign agent for HackerRank Orchestrate’s December 2026 challenge. It reads the brief, performance records and actual creative, then recommends which ad to book, where to run it and how much to spend. Every plan shows the money left and the evidence that could change the decision.

The verified run covers **500 decisions across 30 clients**. It books the full budget in **351** cases, holds part in **145** and holds all of it in **4**. Each request has its own cutoff, objective, protected metric and balance. Requests can describe alternative choices about the same inventory, so the counts describe decisions and the budgets reconcile per request.

[See the Starbucks decision](#one-decision-in-30-seconds) · [Replay the CSV](#reproduce-the-csv) · [Open the dashboard](#explore-the-dashboard) · [Check the results](#what-the-latest-run-did) · [See inference costs](#inference-cost)

## One decision in 30 seconds

Starbucks has **$120 left**. Two standalone bookings project **20 fulfilled orders** and **10% combined seven-day uninstalls**. Seattle projects 3 uninstalls from 20 installs and Boston projects 1 from 20. One extra client limit changes the booking.

| Client limit | Seattle | Boston | Unallocated | Projected orders |
| --- | ---: | ---: | ---: | ---: |
| Case 293 · ≤10% overall | $60 | $60 | $0 | 20 |
| Case 442 · ≤10% overall and ≤12% in each market | $42 | $58 | **$20** | 17 |

Seattle’s standalone rate of **15%** rules out that plan in case 442. The fixed bundle clears both limits with 1/12 in Seattle and 1/18 in Boston, or 2/30 combined. Spending more on rollout requires a revised menu. Any future test is priced separately against the $20 balance.

## How evidence becomes a recommendation

```mermaid
flowchart TD
    accTitle: Campaign decision workflow
    accDescr: Dated records and creative feed the booking and comparison checks. The remaining budget informs future test pricing. The booking and test findings are audited against source records.
    R["Request, brief and cutoff"] --> E["Eligible records and current terms"]
    E --> M["Qualifying outcomes, costs and limits"]
    E --> C["Actual copy, image or served video"]
    M --> B["Book eligible placements and reconcile the balance"]
    C --> B
    E --> T["Reconstruct completed comparisons"]
    C --> T
    T --> N["Explain findings and design any next test"]
    B -->|Remaining budget| N
    B --> A["Audit against source records"]
    N --> A
    A --> O["CSV, traces, verdicts and usage"]
```

<details>
<summary>Follow a request through the implementation</summary>

- **Retrieve.** Join the request and brief to eight SQLite sources. Use delivery IDs to link results, check publication and effective dates, and keep peer deliveries out of the booking candidates. Pending counts stay distinct from settled zeroes. [Evidence retrieval](code/evidence.py)
- **Measure and book.** Sum counts and dollars before division. Rank divisible placements by qualifying outcomes or net contribution per dollar within caps. Compare indivisible reservations and fixed combinations at their quoted prices. This assumes constant returns within the available capacity. [Metrics](code/metrics.py) · [Bookings](code/bookings.py)
- **Check what can run.** Check each restricted asset against its own approval. Apple Vision reads text, objects and faces. SigLIP compares selected frames with spatial descriptions derived from signed instructions. Missing evidence for a required cue blocks the placement. An apparent address conflict outside an explicit production rule triggers a request for confirmation before release. [Placement](code/placement.py) · [Scene matching](code/scenes.py)
- **Interpret results.** Reconstruct both arms, pool compatible disjoint deliveries, separate possible overlap and limit attribution when several features changed together. A historical leader can still fail the current approval. [Comparisons](code/comparisons.py)
- **Plan the next test.** Cite an actual creative cue. Define one change, fixed conditions, randomization and the result that would justify switching. Qwen3 can extract a phrase, draft a hypothesis, critique it or propose a headline. Pricing checks both arms, fees, capacity and reporting lag. [Creative review](code/creative.py) · [Design](code/design.py) · [Drafting](code/specialists.py) · [Pricing](code/trials.py)
- **Verify.** The evaluator rereads original records, recalculates metrics, checks budget and eligibility, and compares client-facing claims with the evidence. Shared rules rebuild creative clearance from recorded observations. [Evaluator](code/evaluation/main.py) · [Measurement methods and limitations](code/methods.md)

</details>

### Why this design

The client decides what viewers must see. In case 71, a runner and a training caption have to appear together in the served cut. In case 192, the buyer needs a side view of the ear clip. Vision supplies the text and image observations, and SigLIP helps distinguish the scenes. These checks change which ad can receive the $150. The booking code then applies dated limits and calculates the balance with decimal arithmetic. Qwen drafts and critiques possible follow-up tests after that calculation.

| Design choice | Evidence and judgment |
| --- | --- |
| Explicit booking rules with bounded language assistance | With visual observations fixed, an earlier replay without language roles changed wording in 76 plans and left every allocation intact. Code owns all spending decisions. Perception can affect eligibility. |
| Cap-aware ranking for divisible spend and exact menu checks for fixed prices | A separate solver matched all 478 divisible choices given the same eligible inventory and linear returns. A crossed-cap control shows when the ranking can fail. A general constrained solver would be warranted if those overlaps appear in the inputs. |
| Screen drafts before same-model critique | A blind read of five distinct drafts favored omission three times, inclusion once and tied once. The agent screens drafts before calling the critic. A second model would add calls and replay inputs. Its effect on draft quality remains unmeasured. |

A review of six prior implementations across five editions shaped two checks. Trace actual tool calls and test what changes when a role is disabled. Verify a recommendation’s supporting facts independently of its booking verdict, including when a wrong count is repeated in its citation. December’s own brief, records and output contract govern the decisions.

## What the latest run did

| Client objective | Full budget booked | Part booked | Entire budget held | Requests |
| --- | ---: | ---: | ---: | ---: |
| Lower cost per qualifying outcome | 293 | 122 | 3 | 418 |
| Increase net value | 43 | 8 | 1 | 52 |
| Increase confirmed outcomes | 15 | 15 | 0 | 30 |
| **All requests** | **351** | **145** | **4** | **500** |

<details>
<summary>See why the agent held money and what could change the decisions</summary>

Of the 145 partial bookings, 125 hit a placement, scope or capacity ceiling, nine hit a shared cap, ten used a whole block and one used a fixed bundle.

| Case | Held | What would change the plan |
| --- | ---: | --- |
| 429 · Stripe | $140 | Both arms recorded zero live-mode misroutes (0/318 and 0/435). An arm needs a 94% first-attempt rate to qualify. The two arms reached 93% and 92%. |
| 470 · CHAGEE | $135 | Get a viable whole-block quote with positive net contribution. |
| 513 · CHAGEE | $135 | Bring the approved creative’s cancellation rate down to 8% or clear a different qualifying asset. |
| 639 · Amul | $150 | Secure approved artwork that resolves the conflicting store address. The full image is locked. |

</details>

**96 completed comparisons** and **121 proposed tests** cover different questions. In case 71, two playback windows produced 69 and 51 qualifying outcomes at equal spend. The estimated efficiency ratio was 1.35, with an approximate 95% interval of 0.94 to 1.94. Equal efficiency remains plausible. The current placement requires the training footage, so the booking follows the approval.

Of 20 priced tests, 12 fit the remaining balance. Six include signed schedules and three clear budget, inventory and timing together. In case 426 the $46 quote exactly fits the $46 balance, but the claims report arrives a day late. The balance remains $46.

**Separate translation from rollout clearance.** In cases 642 and 643, Stripe randomized merchants with the same `es-US` audience setting. The caption changed from English to Spanish, with the original video and Sign Up button. At equal spend the Spanish arm recorded 28 qualifying checkouts versus 14. Its worst-case routing error was 2% in 642 and 3% in 643. The first meets the 2% ceiling and receives $140. The second sends the $140 to the English arm.

**Measure what the client actually asked.** CHAGEE credits orders for either featured drink. The creative question in cases 122 and 446 concerns oolong specifically. A campaign could improve from ten to twelve orders while oolong falls from eight to six. The proposed test keeps the campaign rule for switching ads and records fulfilled orders containing oolong separately in each arm. Without that split, the product question remains open.

**Local validation** passed 37 worked examples, 500 scored requests and 80 focused tests. A separate budget check reconciled all 500 ledgers. All 9,001 deliberately altered cases across 63 categories were rejected, including eight with matching but false audience settings in the finding and its citation. Compared with the December 12 release, 48 plans have clearer explanations, citations or test designs. Every placement, allocation, balance and decision metric matched.

Replay checks that the original data and recorded observations reproduce the same decisions. Planner and evaluator share some parsing and clearance rules, so a shared error can pass both. OCR, frame selection and scene matching can miss or misread a cue. The checks cover local behavior on these inputs. Official scoring and future campaign lift require separate evidence.

### Inference cost

| Full scored run | December 12 | December 13 |
| --- | ---: | ---: |
| Measured text tokens | 40,467 | **41,057** |
| Text tokens per request | 80.93 | **82.11** |
| Qwen calls | 163 | 164 |
| Creative review calls, included above | 50 | 52 |
| SigLIP batches | 11 | 11 |
| Distinct visual inputs | 317 | 317 |
| Metered inference charges | $0 | $0 |

The updated run used 590 additional text tokens (1.5%) across the same 500 requests. Of 121 proposed tests, 74 drafts reached model review including reuse and 67 retained a hypothesis. The run reused 57 language responses and recorded 38,149 input and 2,908 output tokens, including SigLIP text queries. Vision made 951 requests across 317 inputs and exposes no token count. Metered charges averaged $0 per request. Hardware, electricity and development conversations are outside that total.

## Reproduce the CSV

Use Python 3.12. Make the official inputs available at `dataset/` or pass an alternate location with `--dataset`. From the extracted code archive, run this single command with the Python standard library.

```sh
python3 code/main.py --scored --dataset dataset --replay evaluation/scored_traces.jsonl --run-dir reproduction
```

The result is `reproduction/output.csv`. Replay rereads the source data, uses the recorded visual observations and model responses, and rebuilds the plans, checks and CSV without model calls. The extracted archive reproduced the verified CSV byte for byte in forward and reverse trace order. Replay stops when a changed prompt lacks a recorded response or when observations for a repeated prompt or frame conflict. In the checkout, use `runs/evaluation/scored_traces.jsonl` after a live run.

### Explore the dashboard

From the extracted archive with the original inputs available at `dataset/`, optionally run `python3 dashboard/server.py`. The server binds to loopback and reads the archived scored traces automatically. Open the decision, creative, experiments, evidence and checks in a browser. [Local dashboard](http://127.0.0.1:8765/) · [Starbucks case 442 decision](http://127.0.0.1:8765/?case=case_442&view=decision)

Use the filters beside the budget bar to compare the three booking groups. Select **fully held** to inspect every decision that commits $0. The guided cases pair the 293/442 market rules, 71/192 creative approvals and 138/426 trial calendars. The sample view is available after [running the worked examples](#challenge-the-result).

### Run local inference

Use an Apple silicon Mac with Swift, Apple Vision, FFmpeg on the executable path and Python 3.12. The first run downloads pinned model weights. Inference and campaign data stay local. No API key is needed. [Qwen3 4B 4-bit](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit) · [SigLIP base ONNX](https://huggingface.co/Xenova/siglip-base-patch16-224)

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python code/main.py --scored --dataset dataset --vision --studio
```

The live run writes `runs/output.csv`, `runs/scored.json` and `runs/evaluation/`. The archive places the reports and traces directly under `evaluation/`.

| Artifact | What to inspect |
| --- | --- |
| `evaluation/evaluation.md` | A verdict and supporting reasons for each scored request |
| `evaluation/scored_traces.jsonl` | Retrieved records, frame observations, model calls, decisions and checks |
| `evaluation/usage_report.md` | Model calls, tokens by role, per-request averages and estimated metered cost |

Greedy decoding, pinned weights and caching reduce variation in live runs. Vision versions, frame decoding and hardware arithmetic can still affect fresh inference.

### Challenge the result

From an extracted archive after replay, run the following commands. The focused tests expect the supplied inputs at `dataset/`. For a live checkout, substitute `runs/evaluation/scored_traces.jsonl` for the archived trace and `runs/scored.json` for the replay.

```sh
python3 code/evaluation/main.py evaluation/scored_traces.jsonl --dataset dataset
python3 review/check_budgets.py evaluation/scored_traces.jsonl --dataset dataset
SCORED_TRACES=evaluation/scored_traces.jsonl python3 -m unittest discover -s tests
python3 tests/check_evaluator.py reproduction/scored.json --dataset dataset
```

To compare against the 37 worked examples, use live inference on all sample requests and then open the reference answers only in the evaluator.

```sh
.venv/bin/python code/main.py --dataset dataset --limit 37 --vision --studio
python3 code/evaluation/main.py runs/sample.json --dataset dataset --worked-samples
```

The sample comparison checks allocation amounts and placements, balances, metric values and units, applicable worked fields, creative base ads, test IDs, statuses and specified prices. The scored set contains additional rule families. The focused tests and altered traces probe those directly. The evaluator expects exactly one record per scored request by default. Use `--subset` for an intentionally limited scored audit.

<!-- checkout-only -->
### Explore the private checkout

Start with the [running project context](PROJECT_CONTEXT.md) and the [December 13 verification report](HANDOFFS/results/dec13-candidate.md). The [agent handoffs and research index](HANDOFFS/README.md) links each prompt to its evidence, including the [earlier independent findings](PEER_REVIEW_FINDINGS.md). These engineering records stay in the private repository and outside the portable package.

In the private checkout, use the same dashboard command after a live run creates the scored records under `runs/`. Run sample inference to populate the sample view.

For ongoing review, see [project state](docs/PROJECT_STATE.md), [architecture decisions](docs/adr/README.md) and [next review prompts](review/NEXT_PASS.md) in the source repository. To prepare an independently checked local archive, use `python3 scripts/package.py --destination /path/to/staging`. The separate development transcript requires reviewed exports from finished sessions. Follow the official checkout instructions and preserve actual work when labeling allowed redactions.
