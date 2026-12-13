# Campaign agent review index

[Resume the project](../PROJECT_CONTEXT.md) · [Current solution](../README.md) · [Decision log](../docs/PROJECT_STATE.md)

The first four reviewers examined the same private baseline, `ae331b2`. Their findings describe that revision. Stage 05 ranked the evidence. **[Stage 06 records the corrections and the candidate that passed verification](results/06-correction-and-freeze.md).** Start there to check whether a reported failure still applies.

| Stage | Reusable prompt | Evidence and outcome |
| --- | --- | --- |
| 01 | [Prior submissions and judging](01-prior-submissions.md) | [Six systems across five earlier editions](results/01-prior-submissions.md). The transfer tests cover tool use, attribution and sources. |
| 02 | [Blind creative review](02-blind-creative.md) | [Sixteen predictions, frame and copy controls](results/02-blind-creative.md). Several altered assets could wrongly clear. |
| 03 | [Commercial terms](03-commercial-terms.md) | [500 ledgers, 20 quoted tests and counterexamples](results/03-commercial-terms.md). The original purchases reconciled. Two proposed comparisons needed clarification. |
| 04 | [Replay and actual tool use](04-replay-and-tools.md) | [Trace order, missing rows, evidence and model contribution](results/04-replay-and-tools.md). The audit had blind spots on altered copies. |
| 05 | [Synthesize](05-synthesis.md) | [Decision memo](results/05-synthesis.md). Keep the allocation model and resolve demonstrated failures. |
| 06 | [Correct and verify](06-correction-and-freeze.md) | [Implementation and freeze record](results/06-correction-and-freeze.md). Includes the blind check of model review, follow-up controls, verification and rollback. |
| 07 | [Dec 13 Cross-Agent Audits](dec13-cross-agent-audit/README.md) | Three isolated clean-room reviews ([Analysis 1](dec13-cross-agent-audit/ANALYSIS_1_INDEPENDENT_AUDIT.md), [Analysis 2](dec13-cross-agent-audit/ANALYSIS_2_INDEPENDENT_AUDIT.md), [Analysis 3](dec13-cross-agent-audit/ANALYSIS_3_INDEPENDENT_AUDIT.md)) + [Final Synthesis](dec13-cross-agent-audit/FINAL_SYNTHESIS.md), driving the verified [December 13 pass](results/dec13-candidate.md) (`80/80` tests, `9,001/9,001` mutations). |

## Earlier evidence

- [Initial handoff](../CAMPAIGN_AGENT_HANDOFF.md) and [independent review launcher](../START_CLAUDE_REVIEW.md) preserve the sequence of work. Treat any dates, revisions and commands inside these older documents as historical.
- [Claude’s findings](../PEER_REVIEW_FINDINGS.md) cover the earlier `c2a5ec0` baseline. Use the [disposition by finding](../docs/PROJECT_STATE.md#disposition-of-the-independent-review) to see what changed.
- [Advertising research and measurement](../code/methods.md) connects the industry literature to case-level decisions. The [historical systems comparison](results/01-prior-submissions.md#decision-summary) covers competition-specific evidence and its limits.

## Start a focused review

Open a new chat in the private checkout and provide the following instruction, substituting one prompt filename.

> Read the adjacent official checkout’s AGENTS.md and use its single shared development log. Follow HANDOFFS/<prompt filename> and the scope I selected. Verify the working revision and local run hash. Preserve historical evidence. Record independent predictions before reading prior conclusions. Save new findings in a uniquely named report and leave the earlier version intact.

Blind reviewers should receive only their prompt and original inputs until they save predictions. Reuse a track only for new evidence, a changed source or a specific failure. A single integrator reconciles reports and updates the [running context](../PROJECT_CONTEXT.md). Make a separate commit for each accepted correction and include the reproducer.

Historical code links in reports 01–05 point at the reviewed revision. Original data and generated files are identified by local paths. Relative paths in prompts refer to the private checkout unless they name the adjacent official checkout. The research archive excludes the development transcript, local account and session identifiers, generated files and the reviewer’s scratch directory. Some findings quote the original instructions or describe old behavior. The current source and stage 06 take precedence.
