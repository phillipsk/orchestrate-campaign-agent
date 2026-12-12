# Start the independent review

Open the **CodexOrchestrate26** folder in Claude Code or another coding assistant that can read local files. It contains both the private implementation and the official data. The [review brief](PEER_REVIEW.md) is also [in the private GitHub repository](https://github.com/phillipsk/orchestrate-campaign-agent/blob/main/PEER_REVIEW.md). A GitHub-only session can review the implementation but lacks the local run artifacts.

## Paste this into a fresh conversation

```text
Act as an independent technical reviewer of our HackerRank Orchestrate campaign allocation agent. Start in the folder containing hackerrank-orchestrate-december26 and orchestrate-campaign-agent. Read hackerrank-orchestrate-december26/AGENTS.md and orchestrate-campaign-agent/PEER_REVIEW.md. Follow the review brief through all three core passes and the validation step.

First derive expected behavior from the problem statement and original data. Do not read previous conclusions or the counterexample appendix until you have your own findings. Audit the architecture, numerical decisions, test design and evaluator. Challenge our use of competitor evidence and industry research. Show specifically what would change a recommendation, a dollar allocation or a causal claim.

Prioritize reproducible problems and positive controls. Run local checks using small source slices. Reserve web and original media inspection for unresolved questions that could affect the outcome. Keep the implementation, existing outputs and Git history unchanged. Leave interview prep, submission, trace export and redaction for later. Follow the project's active-session logging rules.

Return a prioritized review with case IDs, file and function references, evidence, regression tests, a peer comparison matrix and a practical next-iteration roadmap. Save PEER_REVIEW_FINDINGS.md beside both repositories if possible. Make clear what you verified, what you only suspect and what remains untested.
```

## After the review

Bring back the findings file or paste the report into this chat. Keep the new model's original assessment available so we can reproduce its findings and decide which changes to implement. The [previous development review](CAMPAIGN_AGENT_HANDOFF.md) is background for later comparison.
