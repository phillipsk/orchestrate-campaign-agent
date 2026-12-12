# Campaign allocation agent

The agent retrieves campaign briefs, delivery evidence, dated report snapshots, and A/B test records from the official starter dataset. It checks eligible scopes, ad and scope caps, and secondary limits before recommending rollout. Local Apple Vision extracts visible text and classification labels from creative images and sampled video frames.

## Reproduce the scored run

Requirements for the submitted configuration are Python 3.10+, macOS with Swift and Apple Vision, and FFmpeg. No Python packages or API credentials are required. Get the official starter dataset separately, then run from the solution directory:

```sh
python3 code/main.py --dataset /path/to/official/dataset --scored --vision
python3 code/evaluation/main.py runs/scored.json
```

The run writes `runs/output.csv`, `runs/scored.json`, and the evaluator verdicts, usage report, and machine-readable traces under `runs/evaluation/`. Run without `--vision` to use the portable copy-only configuration. Use `--limit 37` in place of `--scored` to smoke-test the worked sample requests. Native Vision results may vary by OS version.

In the working checkout, run `python3 dashboard/server.py` and open the [local dashboard](http://127.0.0.1:8765). Choose the scored or sample run.

## Review the decisions

The evaluator independently checks dates, eligibility, outcomes, secondary limits, spending, comparison membership, creative references, and test budget arithmetic. A passing verdict covers those structural checks. Individual business judgments still need review.

The planner ranks placements using historical efficiency and caps. Its creative recommendations use OCR and image labels from sampled frames, and its structured test templates use explicit prices and timing where recognized. Inspect creative interpretation, requests with signed or bespoke terms, market-specific test designs, and extrapolation from sparse historical evidence. Some of those requests require manual review of the agent's reasoning before submission. The generated CSV is reproduced through the agent entry point.
