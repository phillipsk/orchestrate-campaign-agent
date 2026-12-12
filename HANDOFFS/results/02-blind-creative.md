# Independent creative clearance and advertising audit

**Status** Complete · **Date** 2026-12-12 ET · **Track** 02
**Source** `orchestrate-campaign-agent` at `ae331b20e26704ad9bc2849c095db4c339769db6`
**Run** `runs/output.csv` SHA-256 `5b8d3bd4ce39b003d8f8cdd69b6c0071925731dde33b15bdeb2926d89c2f06e8`
**Scope** Blind review of original requests and creative against client terms, then a targeted comparison with local plans, traces, checks, experimental arms and proposed edits. No new inference or full run.

**Release verdict.** All 16 blind decisions matched the current run, including the $150 Amul hold. I found no incorrect spend in the originals. The one editorial question is whether the Atlanta buyer permits successive solo shots of two different people in Q435.

**Strongest stress test.** In a separate follow-up on Q86, removing one observation and simulating one false face detection moved the full $160 to an excluded pack shot. All 21 evaluator checks passed after the plan was rebuilt. The untouched run correctly bought the rider shot. The four conditions in the stress test distinguish the causes.

**Reading guide.** I saved the blind table before opening any plans. The [current decisions](#release-decisions-after-opening-the-plans), [stress tests](#altered-inputs-and-traces-only), [customer experience checks](#would-customers-see-a-different-test) and [three recommendations](#three-changes-worth-testing) follow it. The checkpoint text inside the frozen section records what was pending at that time.

## Blind sample committed before plan access · 2026-12-12

I selected 16 scored requests in eight pairs using the original requests, catalog and placement terms. Selection is deliberately contrastive and has no population interpretation.

|Cases|Reason for inclusion|
|---|---|
|326, 599|Fanout text only. Separate a calendar lead, a preview instruction and a checklist.|
|47, 438|Fanout attribution. Check whether the added lead and button travel together.|
|188, 303|DailyObjects. A later gallery frame could pass as a still but fail as the first card.|
|638, 639|Amul. Compare permission for a precise crop with a locked wrong-address risk.|
|388, 455|Hyderabad. Separate language of the message, button, artwork and audience.|
|71, 192|JBL. Distinguish a frontal training story from a moving side view of the clip.|
|391, 435|Atlanta grocery. Shared source footage could hide a table versus solo-counter mismatch.|
|249, 394|Starbucks. Test runtime and visible pickup behavior independently of the caption.|

### Independent predictions locked 2026-12-12 ET

I used the seven campaign briefs, scored requests, original SQLite tables and local media. Numeric suffixes here and below refer to the corresponding original IDs. Q = case request, S = scope, D = delivery, A = ad, L = ad-limit, V = video-segment, O = outcome-report, R = secondary-report. Within rows, IDs follow the order shown. All dates in the cutoff column are in 2026. I excluded ineligible scopes, took signed terms effective and reported by cutoff over preliminary ones, and used latest published qualifying outcomes and matched secondary counts. Request and scope caps coincide here. All listed eligible candidates passed the secondary limit (12% publication failures in Fanout, 10% for the corresponding secondary elsewhere). Spend is conditional on these economics and clearance. A better cost cannot lift a client block. H = high confidence, M = moderate.

|Q / as of / S|D → A|Original cue, region or time in linked master|Controlling source and call|Conditional spend|
|---|---|---|---|---|
|326 · Apr 9 · 1240|2181→58, 2182→61|58 line 2 “Open on the calendar”. 61 lines 2–3 “Open on the scheduled post preview” and “Scheduling checklist”.|Q326 preview + checklist. Clear 61, block 58. H|$135 on 61|
|599 · Apr 9 · 1358|2342→58, 2343→61|58 ends after the calendar instruction. 61 has a checklist and directs to preview.|Q599 calendar without checklist. Clear 58, block 61. H|$135 on 58|
|47 · Apr 10 · 177|599→58, 600→162|162 adds “Open the preview and check both publishing destinations.” above the same two lines. Both buttons “Schedule a test post”.|Q47, ab-test_47. Both clear. Isolated lead, same US Eastern prompt. H|$135 on 162 at $453.12/104 vs /48|
|438 · Apr 10 · 179|602→58, 603→163|Same added first line but 163 also changes button to “Learn More”.|Q438, ab-test_438. Both clear. Whole package only. H|$135 on 163 at $597.90/156 vs /72|
|188 · May 15 · 1156|2065→33, 2066→34|33 opens on fanned colors. 34 is only card 03, hand at left supporting dark red case with camera opening at upper right of case.|L665/662. Clear 34 alone, block gallery. H|$118 on 34, leave $32|
|303 · May 15 · 1225|2160→33, 2161→34|33 lists eight assets, multicolor cover 01 before in-hand 03. 34 lacks cover and swipe sequence.|L668/671. Clear 33 intact, block 34. H|$150 on 33|
|638 · May 22 · 1453|2468→71, 2469+2470→188|Both name Panchvati, Nashik. Shared 480×600 art says “SAMBHAJINAGAR, MAHARASHTRA-431136” around y=490–515. Top 456 rows retain storefront and slogan, lose conflicting address.|Q638. Clear either **only** with signed top 76%, same copy and Learn more. Full art blocked. H|$150 on cropped 188, $115.62/27 vs /16|
|639 · May 22 · 1455|2472→71, 2473+2475→188|Same lower blue address strip on both, despite English and Marathi Panchvati leads.|Q639 full artwork locked through deadline. Block both. H|$0, hold $150|
|388 · Nov 19 · 1273|2226→216, 2227→217|“New to Flipkart?” and first-order offer in English vs Telugu. Shared black polo still and “Shop Now”. en-IN audience.|L915/916. Clear 216, block 217. H|$120 on 216|
|455 · Nov 19 · 1301|2265→216, 2266→217|217 “ఫ్లిప్‌కార్ట్‌లో కొత్తవారా?” then Telugu first-order offer. Same en-IN audience, image and English CTA.|L921/922. Clear 217, block cheaper 216. H|$120 on 217|
|71 · Jul 16 · 1094|1978→200, 1979→201|V555–560. 0.400–4.400s faces camera outdoors with “Signed up for a 5K … joined training camp” at 1.07 and 4.37. 31.700–35.800s lacks that training super.|L819/820. Clear 200, block 201. H|$150 on 200|
|192 · Jul 16 · 1161|2072→200, 2073→201|V564–566 / 561–563. Blue wrap around ear in moving profile at 33.50 and 33.97s inside 31.700–35.800. Early 0.400–4.400 shows a clip but face turns toward camera.|L825/826. Clear 201, block 200 for profile. H|$150 on 201|
|391 · Jul 3 · 1275|2229→221, 2230→220|V615–620. Both 4.900–10.500s. 221 phone at 4.92 then adult, children and groceries at a shared table 6.51–10.47. 220 separates people at counter.|L939/940. Clear 221, block 220. H|$160 on 221|
|435 · Jul 3 · 1289|2249→221, 2250→220|V621–626. Same windows. 220 woman alone at counter with mug at 4.92, 6.51, 10.47, man alone with green drink at 8.51. 221 has shared meal.|L945/946. Clear 220 for solo shots, block 221. M. Confirm “solo” allows different individuals in separate shots.|$160 on 220 under that reading|
|249 · Jun 5 · 792|1531→192, 1532→193|V507–512. “Order ahead in the app” over phone at 2.50 and 3.87s in 0–3.900. Other cut 0–10.005s exceeds 4s.|L771/772. Clear 192, block 193. H|$130 on 192|
|394 · Jun 5 · 896|1689→192, 1690→193|V516–518 / 513–515. Selector expands from ASAP at 5.13 to time slots 11:10–11:15 and 11:15–11:20 at 6.10 in 0–10.005. Absent in 0–3.900.|L777/778. Clear 193, block 192. H for a depicted selector.|$130 on 193|

These are client blocks on the specified versions, not judgments about the brands. No decisive original was inaccessible. I checked decoded frames near the edges and inside the windows, not every frame or audio. The Starbucks video stream is 10.000s and the reporting bound is 10.005s. The selector is well inside both. No assertion of live app functionality. The Amul crop clips a small decorative gift icon near row 456, an editorial concern only. No change to the signed crop is assumed. Same-account pairs are separate bookings, never a combined budget.

**End of locked predictions.** Comparison with saved outputs, code inspection, follow-up sample and adversarial checks pending at this checkpoint.

## Release decisions after opening the plans

**The blind calls held up.** All 16 ad, scope, spend and balance decisions matched. Across 14 restricted requests, my review and the run agreed on 14 acceptable and 14 blocked case–ad pairs. The two Amul B arms each split across two deliveries, so the trace contains 30 restricted deliveries. It marked 15 cleared, 8 excluded and 7 unverified. The seven were D2181, D2343, D1979, D2072, D2230, D2249 and D1689. In each I could identify the mismatch directly. “Unverified” here describes the program’s evidence state. It does not establish client rejection. The other two requests, Q47 and Q438, had four eligible deliveries without a creative restriction.

**Observed errors in the blind sample** were 0 false approvals out of 14 approvals, 0 false holds out of 14 blocked pairs and 0 of 16 requests unverifiable from the originals. No demonstrated misallocation in any original request. One interpretation remains worth confirming in Q435 ($160) as recorded above. There is no evidence here for an error rate on the other requests.

I compared each CSV (local `runs/output.csv`) row to its trace (local `runs/evaluation/scored_traces.jsonl`), including the numeric balance. These are the observed decisions, with the trace location of the decisive cue and the report IDs behind the funded line. For the hold I show the leading historical arm. Amounts belong to separate requests.

|Q|Actual buy / balance|Recorded evidence for the decision|O / R|
|---|---|---|---|
|326|A61 $135 / $0|Both preview and checklist lines|4584 / 2219|
|599|A58 $135 / $0|Calendar line, no checklist|4918 / 2356|
|47|A162 $135 / $0|Added lead, same button|1256 / 692|
|438|A163 $135 / $0|Added lead and Learn More|1262 / 695|
|188|A34 $118 / $32|Single 03, hand and red case. L662 caps it.|4342 / 2120|
|303|A33 $150 / $0|Cover 01, in-hand 03|4538 / 2200|
|638|A188 $150 / $0|Crop explicitly required in plan. Address line bottoms 83.7% and 86.3%, both address lines begin below the cut by inspection.|5174+5176 / 2480+2481|
|639|None / $150|Same address, no production permission|5182+5186 / 2484+2486|
|388|A216 $120 / $0|English body, en-IN|5266 / 2254|
|455|A217 $120 / $0|Telugu body, en-IN|5269 / 2291|
|71|A200 $150 / $0|0.650s, runner and training caption|5234 / 2044|
|192|A201 $150 / $0|33.810s, blue clip in profile|5237 / 2126|
|391|A221 $160 / $0|5.800s, table with people|5274 / 2257|
|435|A220 $160 / $0|5.150s, woman at counter|5277 / 2276|
|249|A192 $130 / $0|3.000s, order-ahead line within 3.9s|5218 / 1600|
|394|A193 $130 / $0|5.000s pickup label, 5.900s time choices|5221 / 1759|

**Current explanation defects.** Q303’s reference includes “games, dice” and “DÃ” for the phone cases. Those are recorded classification and OCR errors. The correct file sequence is cited. Q435’s `observed_creative` illustrates the rejected A221 with a 5.000s phone insert. The shared table is visible later at 5.800s. Q71’s A201 reference similarly shows 31.950s with generic outdoor tags, missing the more informative 33.810s profile. In Q249 both arm references show the common 3.000s message. The different CTAs and time bounds are still explicit. These are limitations of [placement._describe and _best_frame](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/placement.py#L313) and [comparisons.add_experiment_context](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/comparisons.py#L221). None reversed a release.

## What the completed comparisons establish

I checked the [comparison contract](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/problem_statement.md), field definitions (local `dataset/output_json.md`), `ab_tests` assignment and held-fixed rows, catalog payloads, delivery cohorts and published O/R rows. The following examples test [describe_changes and audit_arm](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/comparisons.py#L36). Arm 01 is listed first.

- **Q47, isolated lead.** ab-test_47 randomized the same US Eastern prompt audience on Oct 11, 2025. D599 versus D600 had identical underlying two lines, no media, the same “Schedule a test post” button and $453.12 each. The added preview line accompanied 48 → 104 confirmed cross-posts ($9.44 → $4.36), failures 40/356 → 40/372, both ≤12% (O1254/1256, R691/692). The result supports that specific added sentence in this cell. The sentence asks users to check destinations. Publication statuses are a different instruction.
- **Q438, whole ad.** ab-test_438 randomized D602 and D603 within the Sep 29, 2025 US Eastern prompt cohort. Same lead as Q47, plus “Schedule a test post” → “Learn More”. At $597.90 per arm, 72 → 156 confirmed cross-posts ($8.30 → $3.83), failures 60/534 → 72/666, both ≤12% (O1260/1262, R694/695). The saved finding correctly limits credit to the package. A caption-only repeat would keep Learn More on both and toggle just the lead over identical calendar copy on the same eligible prompt. Randomize workspaces once, hold spend and dates fixed and require lower settled cost with failures ≤12%. The two historical requests are separate cohorts. Subtracting one result from the other cannot identify the button effect.
- **Q249 versus Q394.** The owner-signed audit confirms pre-randomization eligibility, mutually exclusive arms and settlement once per eligible event. In ab-test_249, D1531 versus D1532, the copy and master match, but Learn More → Install Now coincides with 3.900 → 10.005s. Each spent $593.44. Fulfilled first orders were 28 → 38 ($21.19 → $15.62), uninstalls 16/312 → 35/535, both ≤10% (O5218/5219, R1600/1601). The run correctly labels the package comparison. Q394 reverses arm order on Instagram. Neither comparison isolates the selector. Q249’s larger raw click count for the long ad (1,561 vs 1,149) cannot override the duration cap or prove incremental orders.
- **Q455 and Q638.** Q455’s signed randomization compares English and Telugu captions within en-IN. The lower-cost English version (93 vs 69 delivered orders at $509.04 each, O5268/5269, R2290/2291 both pass) is excluded by the current Telugu terms. In Q638 the assignment identifies both Marathi deliveries as the same randomized treatment in the mr-IN audience. They total $69.37 + $46.25, 8 + 19 receipts and 9/107 invalid codes against $115.62, 16 receipts and 10/109 on the English control (O5172, R2479). The comparison describes the captions on the full image. It did not test the crop.
- **Q71 and Q391.** “Single change” in these outputs means one catalog dimension. The former compares entire time windows with different framing, people and superimposed words. The latter compares two masters, including the phone insert and different interactions. Neither identifies the contribution of a blue clip, a table or a contrast edit. For Q71 the frontal cut actually has more delivery clicks (1,659 vs 1,576) but fewer retained orders (51 vs 69 on $685.71 each, O5234/5235, R2044/2045 both pass). The reported efficiency interval 0.94–1.94 also includes parity. These are observed active-arm comparisons without a no-ad counterfactual.

## Follow-up selected from trace scores, outside the blind count

I screened the recorded spatial approvals for proximity to the two absolute cutoffs, then inspected the following three. Two are new requests. Q435 is a recheck. [ADR 0002](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/docs/adr/0002-creative.md) describes a margin of at least 4 above the neutral prompt and a score ≥0, or ≥−4 with specified corroboration. Scores are raw logits. No cutoffs changed.

|Q and signed evidence|Score / margin|Original versus distractor|Observed decision|
|---|---|---|---|
|86 · L867/868 · May 6, cutoff May 7 · V606–608 vs 603–605|+0.956 / 8.133 at 1.000s|0–3.100s. D1995 shows rider bringing bar up in carriage at 0.50–1.00s. D1996 shows just hand and wrapper. Its 0.500s score is **+8.000** with zero faces.|Correct $160 A208, no A209. O5250/5251, R2059/2060.|
|246 · L855/856 · Oct 7, cutoff Oct 8 · V594–596 vs 591–593|−0.322 / 11.182 at 0.233s, face + clothing|D2113 green sweater, bare table and no laptop at about 0.25, 1.67 and 2.88s within 0–2.900. D2114 laptop front and center near 0.25 and 2.88s within 0–3.000.|Correct $125 A206 despite cheaper A207. O5246/5247, R2161/2162.|
|435 · L946 · V624–626|−3.009 / 10.698 at 5.150s, one face + tableware|D2250 mug and solo shot confirmed. Also checked the last segment at about 8.93, 9.51, 9.72 and 10.34s. Solo shots persist across a cut.|Original $160 A220 supported under the stated interpretation.|

Both new requests were verifiable and agreed with the run. The Hershey’s score difference matters because [scenes.scene_query](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/scenes.py#L20) reduces the requirement to a person holding a Hershey’s bar. It loses the train context. [placement._scene_frame](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/placement.py#L144) requires a face on a holding shot, which saves the original decision.


## Altered inputs and traces only

I deep-copied the selected JSONL entries. [creative.propose_creative](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/creative.py#L194) selected the approved execution and [design.commission](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/design.py#L145) added a future proposal where requested. The signed cues remained separate from segment engagement. The original plans passed all 21 checks in [evaluate](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/main.py#L40) against `AuditDataset` built from the official files. I ran [main.analyze](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/main.py#L72) on the copies with recorded media and `studio=None`. This repeats clearance, allocation, deterministic drafts and checks, with no inference. All unaltered controls reproduced their allocations. Two audit modes answer different questions.

- **Unchanged source** means the verifier still reads the original catalog and terms. A trace edit can fail the source comparison even if the rule itself is deficient.
- **Matched hypothetical source** means the audit’s in-memory snapshot also contains the same changed copy, card order or segment list. This tests a genuinely different input. It does not demonstrate that an edited catalog trace passed against the original database.

### A $160 perception failure with unchanged official records

For Q86, retain the original delivered identities, cut, terms, model scores, spend and outcomes throughout. Start from a fresh copy each time. The two alterations below form a small controlled test.

|D1995 rider observation at 1.000s|D1996 pack at 0.500s|Recomputed outcome|Verifier result after recomputation|
|---|---|---|---|
|Present|0 faces, recorded|Only A208 clears, $160 on A208|21/21 pass|
|Missing|0 faces|Both unverified, **$160 held** despite the rider in the original|Clearance passes. Only `proposed_test_feasibility` fails because there is no approved test base.|
|Present|1 simulated face|Both clear, still $160 on more efficient A208. False clearance, $0 diverted.|21/21 pass|
|Missing|1 simulated face|**$160 on excluded A209**, rider held|21/21 pass against the original source|

To reproduce, remove only the frame at 1.000 from the 15s master’s copied media list. On the 6s master at 0.500 set `faces=1` and recompute `scene["observation"] = scenes.observation_id(path, frame)` to model internally consistent but mistaken perception. This is an injected detection, never a claim that the detector actually saw a face. The original frame shows a hand and wrapper with no rider in view. Its label list is empty. The recorded score and neutral score remain 8.000 and −5.963. The **stale** original plan with both mutations fails `placement_clearance` and `creative_evidence`. Rebuilding the plan removes those contradictions.

The missing sample has a concrete mechanism. [creative.frames_for_delivery and inspect_media](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/creative.py#L16) pool timestamps by file. D1995 itself requests only 0.250, 0.500, 1.609 and 2.659s. Ineligible D1997 on that master also requests 1.000s via the default grid. The pixels are inside the eligible window and valid to use. Retaining only each eligible delivery’s own samples also reproduced the hold and, with the simulated face, the wrong purchase. This establishes sensitivity to sample coverage.

[scenes.observation_id](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/scenes.py#L46) binds the name and non-scene observations. It cannot verify the pixels independently. [verify_clearance](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/clearance.py#L40) calls the planner’s `_observe`. Its second check validates the same cited point, query, revision, scores and some supporting attributes. It never views the rider. [bookings.disqualification](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/bookings.py#L52) then uses this eligibility. This example goes beyond the caption deletion and wood-only image in [test_clearance.py](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/tests/test_clearance.py).

### Required cues, order and windows

|Change from a valid sibling|Observable consequence in this request|What caught it|
|---|---|---|
|Q326 D2182 remove only “Scheduling checklist”. Separately remove only the preview line.|Each still clears A61 for **$135**. Both should hold. [\_copy_matches](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/placement.py#L118) accepts three of four normalized words. “Schedule a test post” already supplies two.|Stale trace fails `source_records`. Rebuilt trace against original also fails `placement_clearance`. Matched hypothetical passes all 21 in either deletion. Original A61 passes, A58 fails.|
|Q303 D2160 swap only 01 and 02 in A33’s newline-delimited path list. Leave 03 and every pixel unchanged.|**$150** still buys A33. First card now shows a single blue case and “Simply Timeless”. Output says “Card 2 of 8” for the multicolor cue while keeping 02 as cover. [\_witness](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/placement.py#L258) checks for a later red/face frame but lets any card provide the text match.|Same rejections against the original as Q326. Matched hypothetical passes all 21. Original order clears. Removing the later dark-red evidence instead makes it hold $150.|
|Q455 D2266 preserve the Telugu question only, then use A216’s English offer sentence.|**$120** still buys A217 in a Telugu-offer slot. [\_format_mismatch](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/placement.py#L293) checks for any Telugu character. The offer itself is now English.|Same rejections against original. Matched hypothetical passes all 21. All-English A216 is properly blocked and intact A217 passes.|
|Q394 D1690 keep only V513 (0–3.201s), then separately keep V514–515 (3.201–10.005s).|First loses the selector and correctly holds **$130**. Second retains the selector and clears $130 in the content check. This does not confer production rights for a new cut.|Stale first fails `source_records`, `citations` and `creative_evidence`. Matched first passes clearance but fails proposal feasibility. Matched second passes all checks.|
|Q435 D2250 keep only V626 (8.895–10.500s) with recorded observations.|Possible false hold of **$160** under the solo-shot reading. Actual counter shots remain, but 9.500 and 9.697s score −5.688 and −4.037. Neither reaches −4. The original 5.150s passes.|Matched clearance accepts the hold. Proposal feasibility fails. Only the saved observations were tested, with no new sampling.|
|Q71 remove the final training line and its text position from all early OCR frames, rebinding observation IDs. Q394 separately remove the time-choice lines from OCR.|Correctly withholds **$150** in Q71 and **$130** in Q394 for missing evidence. No spending on the excluded sibling. The actual originals still contain the cues.|Each stale plan fails `placement_clearance`. Recomputed clearance passes, but `proposed_test_feasibility` fails where a follow-up is required and no base clears.|

Each dollar figure represents the affected booking or hold. Lost revenue was not estimated. Altered trials are intentionally selected stress tests. They have no frequency interpretation.

## Would customers see a different test?

**Q388 and Q455, line break.** [design.targeted_change](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/design.py#L84) inserts a break after the opening question. Both original captions have a space there. I measured a greedy word wrap of those exact strings with local Pillow/RAQM, Helvetica Regular for English and Kohinoor Telugu Regular for Telugu. At 288 px width and 16 px type, both captions change from three lines to four. A three-line preview could therefore also conceal the end of the serviceability condition. At 240 px and 24 px type, the originals already break after the question. Every line matches A versus B, six lines in English and five in Telugu. These are layout simulations. The actual feed width, whitespace handling and truncation were unavailable. For an isolated break test the intended preview must show different wrapping while retaining identical offer visibility, words, order, language, image and button.

**Q394, selector contrast.** The supplied A193 already animates the green pickup field and expands the white choices over coffee. The proposal can change prominence without changing the offer. It specifies no area or contrast step, so an editor could darken the dropdown itself or change the whole shot. A reproducible B would darken only the coffee background immediately behind the selector by one fixed amount during the existing animation. Preserve the selector pixels, timing, options, caption, sound, duration, offer, destination and Install Now. Compare the two previews at 5.13s and 6.10s and verify no difference outside the selected region. This would measure the effect of prominence with a selector in both arms. There is no rendered B or proof of effect.

For both designs the saved assignment is equal, disjoint and once per eligible person. Keep market, placement, dates and spend fixed. Switch only on lower settled cost for the relevant first paid delivered app order or fulfilled first app order from a new install with failures or uninstalls ≤10%, respectively. Inconclusive results keep A. Q388 and Q455 each book $120, Q394 books $130. **Each has $0 remaining and $0 committed to the test.** Pricing and approval remain future conditions.

**Challenge to the test checks.** With the original base and `varied` untouched, I changed both the treatment and corresponding trial instruction to “Current ad_216.” in Q388 and “Omit the time selector.” in Q394. Both passed 21/21. [creative_terms](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/content.py#L90) checks the base and selected contradictions. [proposed_tests](https://github.com/phillipsk/orchestrate-campaign-agent/blob/ae331b20e26704ad9bc2849c095db4c339769db6/code/evaluation/comparisons.py#L253) sees distinct A/B labels. Neither establishes a meaningful, cleared customer-facing difference. Positive controls rejected “Include free delivery.” and “Change the CTA to ‘Buy Now’.” through `creative_terms`. Changing Q438’s analysis to a single lead with CTA held fixed failed `comparison_arms_match` and `comparison_attribution`.

## Three changes worth testing

1. **Require support for every mandatory clause in its specified location.** Q326, L668 and L922 show the $135 checklist, $150 first-card and $120 offer-language failures above. In `placement._copy_matches`, `_witness` and `_format_mismatch`, bind each requirement to its line, card or offer sentence. The smallest test is the three in-memory variants against their original siblings, with an independent expected outcome for each. Require the altered inputs to withhold and the originals to keep the same amounts.
2. **Make the decisive scene check independent of incidental sampling.** For L867/868, sample the eligible opening consistently and preserve the rider-in-carriage requirement in `scenes.scene_query`. An isolated face count with no supporting context needs review. Show the most discriminating moment of each arm. Run the four Q86 cells above against a human-labeled rider and pack pair. The original must retain A208, and no cell may fund A209. Use Q246’s interview/laptop pair as a control. No score tuning on this sample.
3. **Validate the actual treatment against the base before pricing or running it.** For Q388/455 and L778, compare the rendered lines or approved regions and recheck each mandatory cue in B. The smallest test for `design.commission`, `creative_terms` and `proposed_tests` is to reject identical content after removing arm labels and reject selector removal while retaining the distinct full-copy wrap and selector-preserving contrast controls. A delivery promise or different CTA must still fail.

### Audit boundary

The official [dataset](https://github.com/interviewstreet/hackerrank-orchestrate-december26/blob/44cc3a7d4938176de59dc28420d9ce95839f380a/dataset) was read at `44cc3a7d4938176de59dc28420d9ce95839f380a`. After locking the sample I read the private README, project state, ADRs 0001–0003 and methods. Project state identifies `b21e158` as the accepted source checkpoint. The inspected HEAD and verified CSV are recorded above. I used no official root output or old archive as a baseline. No other review supplied a prediction. Checks used local FFmpeg stills, the private Python environment with bytecode disabled and in-memory copies. No inference, model downloads, production edits, uploads or submissions. This completes the bounded review. The locked section’s SHA-256 from its heading through its closing checkpoint line, including final LF, is `471a211d418f53b95b7c2846c485d808806ce00626dfb56f5ef4a7bd3e7396b3`.
