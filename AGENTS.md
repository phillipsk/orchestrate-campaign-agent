# Working in the campaign agent repository

This private checkout contains the implementation and engineering record. The sibling `../hackerrank-orchestrate-december26/` contains the original task and inputs. Start with its `AGENTS.md`, `problem_statement.md` and `dataset/output_json.md`. Follow its session and turn instructions in the single adjacent `log.txt`, including delegated work. Keep that log, exports, datasets and generated files out of Git.

- For an independent blind assignment, follow the individual prompt in `HANDOFFS/`. Record source-first expectations before reading prior findings or inspecting plans.
- For other work, read [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) and the latest entry in [project state](docs/PROJECT_STATE.md). Use the [review index](HANDOFFS/README.md) to find the relevant evidence and track. Preserve the previous reports.
- Reproduce a defect with a positive control before changing a rule. Keep fixture IDs in tests. Generate candidates into separate directories under `runs/` and compare every ledger against the selected baseline. Never edit a generated answer by hand.
- Follow the [verification procedure](HANDOFFS/06-correction-and-freeze.md). Record the decision, revision, evidence, hash and remaining risk. Use a new [decision record](docs/adr/README.md) for a material architectural change.
- The private engineering record stays separate from the portable package. Updating private source does not authorize a challenge upload.

## Keep the README and both dashboards current

Before closing a change to business rules, agent or model behavior, architecture, output fields, evaluation, usage or packaging, **check all three views against the same verified revision and run**. This applies even if no dollars moved. Update each affected view in the same pass. Review-only agents flag affected examples and metrics in their handoff. The integrating agent owns the final refresh.

1. **GitHub README** — Check the opening example, diagram, design choices, results, costs and commands against the code, accepted plans, test results and live usage report. Keep checkout-only links after `<!-- checkout-only -->`.
2. **Campaign dashboard** — Check the guided examples and explanations in `dashboard/index.html` alongside the fields, filters and totals in `dashboard/dashboard.js`. Run `python3 -B review/check_dashboard.py` and inspect an affected case and a contrasting control in the browser. If the portable README, viewer or other package inputs changed, rebuild in a fresh directory and verify the extracted copy with its archived traces.
3. **Offline project guide** — In a checkout with the local `personal/` folder, review the examples, architecture, study material and walkthrough against the accepted run. Update the sources under `personal/guide/` and the local notes as needed. Run `python3 personal/guide/build.py` and open `personal/campaign-guide.html`. If the pinned digest or totals differ, reconcile the changed cases before updating the expected values. Keep this folder ignored, outside the case server and out of the archive.

In the handoff, mark each view **updated**, **verified unchanged** or **pending**, with the evidence or reason. If a checkout lacks the local guide, flag that follow-up for the original workspace and continue the other checks. Preserve earlier review reports and distinguish historical metrics from the current run.
