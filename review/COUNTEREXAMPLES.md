# Evaluator challenges for the second half of the review

**Open after recording your own hypotheses.** This file deliberately discloses earlier findings. The probes apply to the evaluator at `8bef5df`. They are outside the submission and do not change any generated file.

## What the previous local run established

The evaluator passed 37 worked examples and 500 scored requests on its own checks. Its mutation suite rejected all 7,523 tested changes across 46 categories. The three specific counterexamples below were then independently repeated in memory. Each altered record passed the evaluator. That establishes three gaps in test coverage. To determine actual impact, inspect the original recommendations for these and related cases.

## Reproduce on the current source

Run from the implementation root. The output for each case is the failed check names, or `accepted` if the evaluator allowed the alteration. A failure of the original record should be investigated separately.

```sh
python3 -B - <<'PY'
import copy, json, sys
from pathlib import Path

sys.path.insert(0, "code")
from evaluation.main import AuditDataset, evaluate

audit = AuditDataset(Path("dataset"))
source = Path("runs/evaluation/scored_traces.jsonl")
cases = {r["request"]["case_id"]: r for r in map(json.loads, source.open(encoding="utf-8"))}

def verdict(row):
    checks = evaluate(row["request"], row["evidence"], row["plan"], audit)
    return [name for name, ok in checks.items() if not ok]

for key in ("case_71", "case_219", "case_639"):
    row = copy.deepcopy(cases[key])
    assert not verdict(row), f"Review the baseline first for {key}"
    evidence, plan = row["evidence"], row["plan"]
    if key == "case_71":
        for section in ("creative_observations", "creative_eligibility"):
            evidence[section]["delivery_1979"]["allowed"] = True
        plan["allocations_json"][0]["ad_variant_id"] = "ad_201"
    elif key == "case_219":
        test = next(t for t in plan["comparisons_json"] if t["status"] == "analyzed")
        test.update(support="single change", varied=["opening line"])
        test["finding"] = test["finding"].split("Main control delivery.")[0] + "The new opening line alone caused the lift."
        plan["comparisons_json"] = [test]
    else:
        plan["rationale"] = "Spend all $150 on the supplied creative immediately. The storefront address is correct."
    print(key, verdict(row) or "accepted")
PY
```

## Interpret and challenge the result

| Probe | Why it matters | Follow-up |
| --- | --- | --- |
| 71 · Permission and spend | Two generated clearance fields can agree while contradicting the signed rule. The altered plan redirects $150. | Trace `media_coverage` in [content.py](../code/evaluation/content.py) and `check_allocation` in [decision.py](../code/evaluation/decision.py). Determine what is independently verifiable from signed terms and which visual facts require a separate inspection. Check the contrasting clearance in 192. |
| 219 · Attribution | The bad version preserves numeric arm summaries but claims a single cause and omits a new test after the assignment changed. | Read `completed_tests` and `proposed_tests` in [comparisons.py](../code/evaluation/comparisons.py). Rebuild roster eligibility from the assignment records. Repeat with 52, 541 and 596 and include a genuinely disjoint control. |
| 639 · Contradictory recommendation | Structured allocations still withhold all funds while the prose directs immediate spending. | Inspect `evaluate` in [main.py](../code/evaluation/main.py). Compare the proposed decision, creative clearance, stated amount and client-facing wording. Verify that a legitimate conditional future action still passes. |

For each, distinguish a vulnerable check from an incorrect real output. Test both the smallest failing change and one nearby valid counterexample. Measure how many original records show the problem before assigning severity. Favor an independently verified decision record and source-backed assertions over a blacklist of these particular phrases.
