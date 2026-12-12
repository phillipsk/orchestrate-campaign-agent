# 0004 · Verify a complete run and spend review calls selectively

Accepted December 12, 2026 · [Evidence and checks](../../HANDOFFS/results/06-correction-and-freeze.md)

## Problem

Every row in a shortened run could pass. A repeated prompt or frame could carry two different observations and trace order could select one. Separately, model review consumed almost half of all text tokens and accepted an unsupported product claim. It also sometimes rejected useful explanations.

## Decision

Check complete source IDs, unique requests and agreement between plan and request before a scored audit or replay. Mark subsets explicitly. Repeated frame observations and prompt responses must agree on the evidence used for decisions. A local invocation and a cache hit can have different usage metadata. The evaluator and packager use the same run-level checks. Replay reconstructs decisions from the original inputs.

Keep costs and permissions in explicit rules. Use the language model for draft text. Screen drafts for unsupported claims and format first. Request a second opinion from the same weights only on surviving hypotheses. Withhold a declined hypothesis while keeping the test arms, cost, timing and decision rule. Record actual calls, reuse and dispositions so the contribution can be measured.

Check report facts against source-derived arm values and terms before comparing generated prose. This uses a shared formatter. The auditor also checks attribution, supporting records and changes to the original ads. A false statement copied into its own citation must fail.

## Consequences and review trigger

Exact replay can reproduce an incorrect observation. Shared rules and formatting can repeat a mistake. Preserve source-first readings, adversarial copies and a separate budget solver. A six-pair blind read found mixed value for critique on five distinct drafts. Retain this limited role pending a larger paired study on previously unseen campaigns. Reopen it if a cheaper approach matches the factual and usability checks or an alternative produces repeatable improvements per token without compromising evidence quality.
