# Campaign allocation agent

Work in progress for HackerRank Orchestrate. The sample baseline retrieves campaign briefs, delivery evidence, report snapshots, and comparison records at the request cutoff. It allocates against eligible placements for cost-per-outcome requests with a confirmed passing secondary metric and leaves the remaining budget unallocated. The evaluator checks eligibility, budget reconciliation, report dates, confirmed outcomes, secondary limits, spending caps, and reported comparison membership. Completed comparisons report evidence by arm when the deliveries can be pooled.

## Run the sample pilot

Use Python 3.10 or later. Point `--dataset` at the official starter checkout's dataset directory or link it as `dataset` at the project root.

```sh
python3 code/main.py --dataset ../hackerrank-orchestrate-december26/dataset --limit 37
python3 code/evaluation/main.py runs/sample.json
python3 dashboard/server.py
```

Open [the dashboard](http://127.0.0.1:8765). It shows one sample at a time and reads the latest local run on reload. Sample runs make zero model calls.

The pilot leaves proposed test design, multimodal creative evidence, additional objective types, evaluation of creative reasoning, and scored submission generation for subsequent implementation.
