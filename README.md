# Campaign allocation agent

A client asks which ad to book, which market to use and whether the evidence justifies spending the full budget. Each request is its own decision. The agent returns placements, dollar amounts, the unallocated balance, evidence for the choice and any follow-up experiment.

## Reproduce the submitted CSV

From the extracted archive, make the official kickoff inputs available at `dataset/` or pass their location with `--dataset`. Python 3.12 is the tested version. For a portable reproduction with the Python standard library and the recorded model observations, run

```sh
python3 code/main.py --scored --dataset dataset --replay evaluation/scored_traces.jsonl --run-dir reproduction
```

The result is `reproduction/output.csv`. Replay reads only the recorded frame observations and model responses keyed by revision, prompt and generation length. It queries the original SQLite files, reads the briefs and requests, rebuilds all decisions and runs the evaluator. A new prompt with no recorded response stops the run. This route checks reproducibility and cannot independently verify perception. The archived usage report comes from the live run.

## Run the models from scratch

Use an Apple silicon Mac with Swift, Apple Vision, FFmpeg on the executable path and Python 3.12. The first run downloads the [MLX Qwen3 4B Instruct weights](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit) at the revision pinned in [specialists.py](code/specialists.py). The campaign inputs and model inference stay local. No API key is needed.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python code/main.py --scored --dataset dataset --vision --studio
```

This is the configuration that produced the submitted file. It writes `runs/output.csv`, `runs/scored.json` and three files in `runs/evaluation/`. The archive includes the live reports and traces under `evaluation/`. In the source checkout, the generated files are ignored. The dashboard and packaging utility are checkout tools and are unnecessary for reproduction.

| Artifact | Review |
| --- | --- |
| `evaluation/evaluation.md` | One verdict per request with evidence IDs, reasons and comparisons |
| `evaluation/scored_traces.jsonl` | Inputs, retrieved evidence, observed frames, prompts by role and context, model responses, plans and individual checks |
| `evaluation/usage_report.md` | Measured language tokens, model invocations, averages and estimated metered cost |

Vision runs OCR, image classification and face detection on selected stills and video frames. These operations have no text token count. MLX uses greedy decoding and reuses identical prompts within a run. Native model versions, frame decoding and hardware arithmetic can affect fresh runs. The metered cost excludes hardware, energy and development conversations.

## How a decision is made

1. **Retrieve the account record.** [Evidence](code/evidence.py) joins the campaign brief, requests and eight databases at the reporting cutoff. The case determines the current budget. Signed terms apply from their effective dates. A missing or pending count stays distinct from a measured zero.
2. **Check the actual creative.** [Placement review](code/placement.py) tests visible cues, copy and playback windows against the active clearance. [Creative inspection](code/creative.py) connects edits to images, specific times or lines. Peer material can suggest a technique. Spending stays with eligible client ads.
3. **Choose a booking.** [Metrics](code/metrics.py) reconstruct outcomes and guardrails from counts. [Bookings](code/bookings.py) compares whole reservations and allowed bundles at signed prices. For divisible spend the solver assumes constant historical efficiency within the permitted capacity. It protects scope, ad and shared limits and keeps unsupported money unallocated.
4. **Interpret completed experiments.** [Comparisons](code/comparisons.py) reconstructs assignment from delivery IDs. It sums disjoint comparable batches, reports potentially overlapping cohorts separately and compares full variants when multiple attributes changed. The result is linked to the current rollout and any approval that overrides the historical leader.
5. **Design a follow-up.** [Design](code/design.py) specifies the single change, controls, assignment unit and decision rule. For proposed experiments, a local model drafts a hypothesis and a separate call to the same model critiques it. Rejected text is omitted. For a new still the art director can propose a headline. The program keeps control of product, CTA, eligibility, dates and dollars. [Trial pricing](code/trials.py) compares both arms, fees, available participants and reporting lag with the remaining balance and deadline. Test costs stay outside rollout spend.
6. **Audit before release.** The [evaluator](code/evaluation/main.py) independently queries the original records, recomputes metrics and spending constraints and checks source coverage, comparison membership, creative evidence, test terms and timing. At packaging, each CSV field must agree with its trace and each case must pass a fresh evaluation.

See [Decision methods and case studies](code/methods.md) for the measurement research, why a measured winner can receive zero and when a proposal requires more evidence.

## Verify the checks

From the archive, audit the submitted traces and probe the evaluator against deliberately corrupted copies of the reproduced decisions.

```sh
python3 code/evaluation/main.py evaluation/scored_traces.jsonl --dataset dataset
python3 tests/check_evaluator.py reproduction/scored.json --dataset dataset
```

To compare a fresh run of all 37 worked examples with the published sample output, run

```sh
.venv/bin/python code/main.py --dataset dataset --limit 37 --vision --studio
python3 code/evaluation/main.py runs/sample.json --dataset dataset --worked-samples
```

The worked examples are available only to the comparison command. It checks normalized placements, balances, reference metrics within rounding tolerance, comparison IDs and statuses, and whether a creative recommendation is present. Local pass counts measure those checks. They cannot establish the official score, confirm every visual inference, or prove that a proposed treatment will increase sales.

## Review in the source checkout

Run both live commands with their default output directory. Start `python3 dashboard/server.py` and open the [local dashboard](http://127.0.0.1:8765/). Select a review group and case, then inspect the decision, creative, experiments, evidence and agent review. Open **Project decisions & research** for the reasoning behind the approach. The server binds to loopback only.

To prepare a fresh local code archive and generated CSV, run `python3 scripts/package.py --destination /path/to/submission-checkout`. The development transcript is a separate upload. Package only reviewed exports of finished sessions. Keep all supplied inputs, generated reports, campaign assets and private logs out of source control.

For a local privacy review, run `python3 scripts/review_traces.py /path/to/staged/agent-trace` on copies made after the relevant sessions close. This prints flagged file locations and categories without reproducing the matching text. Check the actual exports for personal details, unrelated tabs and app lists, credentials and embedded attachments. Preserve the real conversation and tool activity. Label redactions in the staged copies and document omissions in the development log. The scan cannot guarantee privacy.

After review, add `--reviewed-traces /path/to/staged/agent-trace --reviewed-log /path/to/staged/log.txt` to the packaging command. The trace directory should contain a subdirectory for each tool. The local source log remains append-only.
