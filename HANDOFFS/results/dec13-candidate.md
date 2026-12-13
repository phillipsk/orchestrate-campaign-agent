# December 13 campaign review

The revised package clarifies the evidence or proposed test in 48 of 500 requests. It produces the same 500 rollout ledgers and decision metrics as the December 12 release. Each request is a separate decision. All 351 full bookings, 145 partial bookings and four full holds reconcile.

This candidate was built from revision `1ab7eff` using the original inputs at `44cc3a7` and promoted to `main`. Local release artifacts (excluded from Git) are stored under `runs/dec13-review/release/`, while the earlier December 12 control remains archived locally under `runs/guide-check/release/`.

| Check | December 12 | December 13 |
| --- | ---: | ---: |
| Worked cases | 37/37 | 37/37 |
| Scored checks | 500/500 | 500/500 |
| Budget checks | 500/500 | 500/500 |
| Unit tests | 69/69 | 80/80 |
| Rejected altered records | 8,963/8,963 | 9,001/9,001 |
| Dashboard tests | 2/2 | 2/2 |
| Text tokens | 40,467 | 41,057 |
| Qwen calls | 163 | 164 |
| Metered model cost | $0 | $0 |

## What changed

- All eight language comparisons now identify both caption language and audience setting. Cases 642 and 643 use the assignment descriptions and delivered openings to confirm the English-to-Spanish change. Both retain the two opening quotes. A second difference can warrant whole-ad attribution even if the button stayed fixed. Cases 640 and 641 still support different levels of attribution.
- Ten cases have clearer citations. Both GitHub references cite the release-note heading and Highlights at 11.179 seconds. The postal heuristic preserves all eight genuine storefront citations. All underlying frame observations and all 135 clearance decisions match the December 12 data.
- Twenty-five proposals describe an edit suited to the actual medium. The stills use conditional margin or background edits. Video previews check the cited interval. Six cue-extraction fallbacks use the approved source wording. The price-led test preserves the amount and its four-line qualifier together.
- Twelve tests identify the merchant or developer audience for assignment. The draft filter withholds unsupported audience assumptions and suggestions that rely on perceived eligibility. The scoring run retained 67 hypotheses from 74 review prompts including reuse.
- The reasons in 52, 219, 541 and 596 name the excluded ad and delivery. The paired 457 control still pools verified disjoint deliveries. Historical evidence from ineligible scopes remains visible with scope citations and dashboard labels. No excluded scope received funding.

## Checks and limits

The first candidate accepted 19 edits that removed video preview instructions. The revised evaluator rejects all 28 missing previews, all eight coordinated audience-setting changes and all four incorrect excluded-delivery references. The full suite covers 63 alteration categories. All 96 completed comparisons retain their arm results. The 121 proposed tests retain their budgets, decision rules and schedules.

Both the worked set and the scored set ran with live local models. The extracted 47-file archive passed all 80 tests and the full corruption suite. Replaying its recorded inputs in forward and reverse order reproduced the new CSV byte for byte. The independent optimizer checks 478 divisible decisions given the existing eligibility evidence. The remaining 22 involve fixed bookings. These local controls do not estimate hidden grading or future lift. OCR and assignment-language parsing can still miss unfamiliar evidence. The edits remain proposals subject to client approval.

| File | SHA-256 |
| --- | --- |
| code.zip | `22b9618574167fd63ae8657056b6e46be0f6a37cd8ba6baff0be45aa325c2125` |
| output.csv | `d244a2a9078b34e153c0a72dd1e2c57ad89674d8ffebd6b781260aa60c867141` |

The challenge requires a separate transcript archive with the reviewed development log and the relevant exported sessions. This candidate covers the code and CSV only.

## Reviewer materials

- **README updated.** The portable copy explains the model roles, Stripe guardrails and the 590-token increase. Its setup and local links were checked against the extracted archive.
- **Campaign dashboard updated.** Chrome rendered the Spanish comparison, the separate CTA-change control, the GitHub Highlights citation and the Amul address control. The private copy runs with `python3 dashboard/server.py --port 8776`.
- **Offline guide updated.** The guide embeds the December 13 digest, all 500 decisions and updated review figures. Chrome rendered the review and decision chapters. The local interview notebook includes the corrected Stripe hold and additional worked examples.
