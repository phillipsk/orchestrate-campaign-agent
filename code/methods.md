# How the evidence changes a booking

The brief defines success. The request sets the available dollars and cutoff. Signed records constrain the permitted rollout. Published research informs how to interpret those records. No external effect size or peer conversion rate enters the allocation.

## Start with the qualifying event

A recent delivery has had less time to accumulate confirmed outcomes. **evidence.attach_reports** matches the event and takes only reports available by the cutoff. **metrics.report_status** distinguishes settlement in progress from zero and from an unusable measurement. [Google Ads on conversion lag](https://support.google.com/google-ads/answer/9347065?hl=en)

**Check.** The signed seven-day household count in case 164 is 23. A rolling dashboard includes duplicates and shows 27. In 323 a signed count of 13 changes the booking. The paraphrase checks in **tests/test_contracts.py** cover both choices. A separate control contrasts a settled zero in 55 with a pending count in 210.

## Value the next dollar

For divisible media, rank confirmed qualifying outcomes per dollar for the cost and volume objectives. For net value, subtract the campaign incentive from the qualifying unit value, multiply by the count, subtract media spend and divide by spend. Reject nonpositive net contribution. The ledger keeps cents and floors fractional capacity. The same historical average can overstate the return on extra spend when audiences saturate.

**Check.** In 59, projecting 28.998 whole orders yields 28. Rounding up would credit an order the reservation cannot support. For a menu, compare legal projected combinations. In 442, 20 projected orders clear the combined uninstall ceiling but violate the Seattle ceiling. The 17-order bundle leaves $20. **review/check_budgets.py** cross-checks divisible plans with a separate optimizer. **tests/test_contracts.py** covers conflicting caps, ties and projection rules.

## Separate the ad from the effect

Gordon and colleagues found that observational comparisons can disagree with randomized advertising experiments. **comparisons.audit_arm** checks assignment and pooling, **describe_changes** inspects the actual payload, and **evaluation.claims** reconstructs differences before accepting attribution. [Gordon and colleagues on field experiments](https://www.kellogg.northwestern.edu/academics-research/research/detail/2019/a-comparison-of-approaches-to-advertising-measurement-evidence-from/)

**Check.** In 219 the treatment includes a refill roster. Summing it into the original arm could double-count subjects. Keep the batches separate and rerun on a deduplicated population. In 640 the tested caption changes and the button is the same. In 641 the button changes too. The difference describes the entire ad. **tests/test_claims.py** challenges these conclusions while preserving the numeric summaries.

## Quantify uncertainty without changing the contract

Lewis and Rao document how imprecise advertising return estimates can be even in large experiments. **comparisons.precision_note** describes uncertainty in observed outcomes per dollar, a different quantity from return on investment or incremental lift. [Lewis and Rao on advertising measurement](https://academic.oup.com/qje/article-abstract/130/4/1941/1914592?login=false)

For two unbroken arms with confirmed primary measurements, positive spend and at least ten outcomes each, divide B’s outcomes per dollar by A’s. The approximate 95% interval multiplies and divides the ratio by exp(1.96 × √(1/countA + 1/countB)). This log-Wald calculation assumes independent Poisson counts and fixed exposures. Ten is a small-count screening rule. Clustering, correlated purchases, overdispersion and multiple comparisons can weaken the interpretation. The result is descriptive and never relaxes a limit. [Statsmodels two-rate interval methods](https://www.statsmodels.org/stable/generated/statsmodels.stats.rates.confint_poisson_2indep.html)

**Check.** Case 71 has 69 versus 51 outcomes at equal spend. The ratio is about 1.35 with an interval of 0.94 to 1.94. Equal efficiency remains plausible. Only the training footage satisfies the placement. **tests/test_measurement.py** verifies the calculation and suppresses intervals on missing or sparse counts.

## Use peers to design a test

Blake, Nosko and Tadelis found that paid-search response varied with prior shopping frequency. A different audience mix can change an aggregate result. **comparisons.peer_context** checks audience, placement, event and window before making a descriptive comparison. **creative._peer_hypothesis** selects a quoted cue that the client execution lacks. [Blake, Nosko and Tadelis on customer heterogeneity](https://www.nber.org/papers/w20171)

**Check.** In 68 New Balance counts a broader set of interactions over a different window. In 384 the outbound click definitions line up. Neither establishes a Nike order target. In 160 a delivery message inspires a test of what happens after Cadbury confirms a claim. Copying another company’s delivery promise would change the offer. **tests/test_measurement.py** removes or scales peer reports across all 20 cases and verifies client funding is unchanged.

## Inspect the actual presentation

The Google and Kantar video guide treats attention and the next action as creative design levers. **creative._segment_edit** uses CTA clicks per 100 playbacks at the start of a segment to choose a moment worth testing. Later viewers are a selected population. Only a comparison on the client’s qualifying event with the secondary limit protected can justify scaling an edit. [Google and Kantar on video creative](https://business.google.com/en-all/resources/articles/abcds-of-effective-video-ads/)

**Check.** Worked case 34 asks about the opening versus a later selector. Cases 71 and 192 have opposite placement instructions for two windows of the same source video. **tests/test_clearance.py** removes required caption evidence and substitutes a different still in 409. Both mutations must withhold the booking. A replay reuses visual observations, so original media still merits review.

An approval can name several required elements. Check the scheduled preview and checklist separately in 326. For a gallery in 303, check the multicolour cover on the first card and the in-hand detail on a later card. For the commuter in 86, require both a direct match on the product being held and evidence of the rider in the preceding second of the served cut. The two observations are correlated and the score margins are heuristic. **tests/test_asset_review.py** removes mandatory cues and introduces a false face detection on the pack.

## Price the trial and ask what it could teach

Microsoft’s experimentation guidance connects a falsifiable change with a suitable assignment unit, an outcome and guardrails. **design.commission** specifies disjoint arms and a decision rule. **trials.assess_trial** prices both arms, adds one-time fees once and checks the remaining balance without reducing it. Delivery days round up and the reporting lag follows the last delivery. [Microsoft Research on experiment design](https://www.microsoft.com/en-us/research/articles/patterns-of-trustworthy-experimentation-pre-experiment-stage/)

For signed enrollment minima, **trials.signed_slots** gives a planning illustration. For an independent binary outcome and n people in each arm, assume 50% baseline response to illustrate high variance. An approximate minimum detectable difference in percentage points is 100 × (1.96 + 0.84) × √(0.5 / n) at two-sided 5% significance and 80% power. This small-sample approximation cannot establish power for cost, net value or the guardrail. Before launch, estimate those from the actual baseline, decision threshold and randomization unit. [UBC on comparing independent proportions](https://www.stat.ubc.ca/~rollin/stats/ssize/b2)

**Check.** Case 433 can deliver 16 eligible participants per arm in a day. Two reporting days allow a February 25 result. A roughly 49.5-point detectable difference makes this a pilot. In 459 only 13 per arm are available. **tests/test_measurement.py** checks all 20 priced requests and a zero-throughput control.
