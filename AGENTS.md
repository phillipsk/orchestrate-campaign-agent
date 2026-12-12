# Working in the campaign agent repository

This private checkout contains the implementation and engineering record. The sibling `../hackerrank-orchestrate-december26/` contains the original task and inputs. Start with its `AGENTS.md`, `problem_statement.md` and `dataset/output_json.md`. Follow its session and turn instructions in the single adjacent `log.txt`, including delegated work. Keep that log, exports, datasets and generated files out of Git.

- For an independent blind assignment, follow the individual prompt in `HANDOFFS/`. Record source-first expectations before reading prior findings or inspecting plans.
- For other work, read [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) and the latest entry in [project state](docs/PROJECT_STATE.md). Use the [review index](HANDOFFS/README.md) to find the relevant evidence and track. Preserve the previous reports.
- Reproduce a defect with a positive control before changing a rule. Keep fixture IDs in tests. Generate candidates into separate directories under `runs/` and compare every ledger against the selected baseline. Never edit a generated answer by hand.
- Follow the [verification procedure](HANDOFFS/06-correction-and-freeze.md). Record the decision, revision, evidence, hash and remaining risk. Use a new [decision record](docs/adr/README.md) for a material architectural change.
- The private engineering record stays separate from the portable package. Updating private source does not authorize a challenge upload.
