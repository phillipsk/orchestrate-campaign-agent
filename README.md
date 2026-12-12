# Are the campaigns working?

**Where should the next dollar go?** This agent turns a marketing request into a booking recommendation. It identifies the ad and placement, recommends an amount, and explains what would justify spending any remaining balance. The client’s qualifying result drives the decision. Clicks and video engagement can suggest what to test next.

The December campaign archive contains **500 independent decisions across 30 clients**. Each has its own decision date, objective, protected metric and remaining budget. Two rows for the same client can describe different choices about the same inventory. Adding their budgets would overstate actual spend.

## One decision in 30 seconds

Starbucks has $120 left. Two standalone bookings project 20 fulfilled orders. Seattle projects three uninstalls from 20 installs, Boston one from 20. Together that is 4/40, exactly 10%.

| What the client requires | Seattle | Boston | Unallocated | Projected orders | Why |
| --- | ---: | ---: | ---: | ---: | --- |
| Case 293 · at most 10% overall | $60 | $60 | $0 | 20 | The combined standalone plan passes. |
| Case 442 · also at most 12% in each market | $42 | $58 | **$20** | 17 | Seattle alone would reach 15%. The fixed bundle passes at 1/12 and 1/18. |

In 442 the buyer cannot prorate the menu. The $20 stays available until the client changes the options. A future test would be priced against that balance separately.

## How evidence becomes a recommendation

```mermaid
flowchart TD
    A["One request · brief · decision date"] --> B["Read eligible records and signed terms"]
    B --> C["Measure qualified outcomes, costs and limits"]
    B --> D["Inspect the actual copy, image or served video"]
    C --> E["Check eligibility and choose a booking"]
    D --> E
    E --> F["Funded placements + unallocated balance"]
    B --> G["Reconstruct completed A/B comparisons"]
    G --> H["Explain the evidence and design any next test"]
    F --> H
    P["Peer creative and comparable engagement"] -.-> H
    H --> I["Audit source records, claims and dollars"]
    I --> J["CSV plan · trace · verdict · usage report"]
```

- **Retrieve.** [Evidence](code/evidence.py) joins the request and brief to eight SQLite sources. It uses delivery IDs to link results, checks publication and effective dates, and keeps peer deliveries out of the booking candidates. Pending counts stay distinct from settled zeroes.
- **Measure and book.** [Metrics](code/metrics.py) sums counts and dollars before division. [Bookings](code/bookings.py) ranks divisible placements by qualifying outcomes or net contribution per dollar within caps. It compares indivisible reservations and fixed combinations at their quoted prices. This assumes constant returns within the available capacity.
- **Check what can run.** [Placement](code/placement.py) checks each restricted asset against its own approval. Apple Vision reads text, objects and faces. [SigLIP](code/scenes.py) compares selected frames with spatial descriptions derived from signed instructions. Missing evidence for a required cue blocks the placement. An apparent address conflict outside an explicit production rule triggers a request for confirmation before release.
- **Interpret results.** [Comparisons](code/comparisons.py) reconstructs both arms. It pools compatible disjoint deliveries, separates possible overlap and limits attribution when several features changed together. A historical leader can still fail the current approval.
- **Plan the next test.** [Creative review](code/creative.py) cites an actual cue. [Design](code/design.py) sets one change, fixed conditions, randomization and the result that would justify switching. [Qwen3](code/specialists.py) can extract an approved phrase, draft a hypothesis, critique it or propose a headline. The drafting and review prompts share a model. Neither controls spend. [Pricing](code/trials.py) checks both arms, fees, capacity and reporting lag.
- **Verify.** The [evaluator](code/evaluation/main.py) rereads original records, recalculates metrics, checks budget and eligibility, and compares the client-facing claims with the evidence. Creative clearance is rebuilt from recorded observations using shared rules. Replay cannot establish that a model saw the right thing. See [measurement methods and limitations](code/methods.md).

## What the latest run did

| Client objective | Full budget booked | Part booked | Entire budget held | Requests |
| --- | ---: | ---: | ---: | ---: |
| Lower cost per qualifying outcome | 293 | 122 | 3 | 418 |
| Increase net value | 43 | 8 | 1 | 52 |
| Increase confirmed outcomes | 15 | 15 | 0 | 30 |
| **All requests** | **351** | **145** | **4** | **500** |

Of the 145 partial bookings, 125 hit a placement, scope or capacity ceiling, nine hit a shared cap, ten used a whole block and one used a fixed bundle. The four full holds illustrate different constraints.

| Case | Held | What would change the plan |
| --- | ---: | --- |
| 429 · Stripe | $140 | Meet the 94% first-attempt floor and verify zero live-mode misroutes. |
| 470 · CHAGEE | $135 | Get a viable whole-block quote with positive net contribution. |
| 513 · CHAGEE | $135 | Bring the approved creative’s cancellation rate down to 8% or clear a different qualifying asset. |
| 639 · Amul | $150 | Secure approved artwork that resolves the conflicting store address. The full image is locked. |

**96 completed comparisons** and **121 proposed tests** cover different questions. In case 71, two playback windows produced 69 and 51 qualifying outcomes at equal spend. The estimated efficiency ratio was 1.35, with an approximate 95% interval of 0.94 to 1.94. Equal efficiency remains plausible. The current placement requires the training footage, so the booking follows the approval.

Of 20 priced tests, 12 fit the remaining balance. Six include signed schedules and three clear budget, inventory and timing together. In case 426 the $46 quote exactly fits the $46 balance, but the claims report arrives a day late. The balance remains $46.

**Measure what the client actually asked.** CHAGEE credits orders for either featured drink. The creative question in cases 122 and 446 concerns oolong specifically. A campaign could improve from ten to twelve orders while oolong falls from eight to six. The proposed test keeps the campaign rule for switching ads and records fulfilled orders containing oolong separately in each arm. Without that split, the product question remains open.

**Local validation** passed all 37 worked examples and 500 scored requests on the implemented checks. A second solver found no better eligible allocation for the 478 divisible requests. The evaluator separately checked the 22 discrete decisions. All 8,963 deliberate corruptions across 61 categories were rejected. These include 91 cases where the same incorrect counts appeared in both a conclusion and its citation. These figures measure internal consistency and regression coverage. They cannot establish an official score or future campaign lift.

## Reproduce the CSV

Use Python 3.12. Make the official inputs available at `dataset/` or pass an alternate location with `--dataset`. From the extracted code archive, run this single command with the Python standard library.

```sh
python3 code/main.py --scored --dataset dataset --replay evaluation/scored_traces.jsonl --run-dir reproduction
```

The result is `reproduction/output.csv`. Replay uses only the recorded visual observations and model responses. It rereads the source data and rebuilds the plans, checks and CSV. A changed language prompt without a matching response stops replay. The private checkout keeps generated files out of Git. There, use `runs/evaluation/scored_traces.jsonl` after a live run.

### Run local inference

Use an Apple silicon Mac with Swift, Apple Vision, FFmpeg on the executable path and Python 3.12. The first run downloads pinned [Qwen3 4B 4-bit](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit) and [SigLIP base ONNX](https://huggingface.co/Xenova/siglip-base-patch16-224) weights. Inference and campaign data stay local. No API key is needed.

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

The measured run used **163 Qwen calls, 11 SigLIP batches and 317 distinct visual inputs**. Vision ran three requests per input. The agent reused 56 language responses. Rules screen drafts for unsupported claims before model review. Across 121 proposed tests, 72 drafts reached review and 66 retained a hypothesis. The total was **40,467 text tokens**, or **80.93 per request**, with **$0 metered inference charges**. Hardware, energy and development conversations are excluded. Greedy decoding, pinned weights and caching reduce variation. Vision versions, frame decoding and hardware arithmetic can still affect fresh inference.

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

The sample comparison checks allocation amounts and placements, balances, metric values and units, applicable worked fields, creative base ads, test IDs, statuses and specified prices. The scored set contains additional rule families. The focused tests and altered traces probe those directly. The evaluator expects exactly one record per scored request by default. Use `--subset` for an intentionally limited scored audit. Conflicting observations for a repeated prompt or frame invalidate replay.

<!-- checkout-only -->
### Explore the private checkout

Start with the [running project context](PROJECT_CONTEXT.md) and the [correction and verification report](HANDOFFS/results/06-correction-and-freeze.md). The [agent handoffs and research index](HANDOFFS/README.md) links each prompt to its evidence, including the [earlier independent findings](PEER_REVIEW_FINDINGS.md). These engineering records stay in the private repository and outside the portable package.

Run both live commands, start `python3 dashboard/server.py`, then open the [local dashboard](http://127.0.0.1:8765/). Inspect the decision, original creative, experiments, evidence and checks for any request. The server binds to loopback. The dashboard and project history are checkout tools.

For ongoing review, see [project state](docs/PROJECT_STATE.md), [architecture decisions](docs/adr/README.md) and [next review prompts](review/NEXT_PASS.md) in the source repository. To prepare an independently checked local archive, use `python3 scripts/package.py --destination /path/to/staging`. The separate development transcript requires reviewed exports from finished sessions. Follow the official checkout instructions and preserve actual work when labeling allowed redactions.
