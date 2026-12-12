"""Price separate two-arm trials and check enrollment and settlement calendars."""

from datetime import date, timedelta
from decimal import Decimal
from math import ceil, sqrt
import calendar
import re

MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
DATE = r"\b(?:\d{4}-\d\d-\d\d|(?:" + "|".join(MONTHS) + r") \d{1,2})\b"
AMOUNT = r"\$(\d+(?:\.\d{1,2})?)"
WORDS = "zero one two three four five six seven eight nine ten".split()


def read_date(text, start, role):
    # Even the only date in a note may just be the date it was published.
    def relevant(m):
        prefix, suffix = text[:m.start()], text[m.end():]
        if role == "start":
            verb = re.search(r"\b(?:starts?|begins?|slot is)(?: on)?\s+$", prefix, re.I)
            return verb and not re.search(r"(?:\b(?:never|not|cannot|may|might|could)|n['’]t)\s+$",
                                          prefix[:verb.start()], re.I)
        return (re.search(r"\b(?:(?:reports?|settles?|result|readout) by|review is on|deadline is)\s+$",
                          prefix, re.I)
                or re.match(r"\s+(?:result deadline|readout|review)\b", suffix, re.I))

    matches = [m for m in re.finditer(DATE, text, re.I) if relevant(m)]
    if not matches:
        return None
    if len(matches) > 1:
        raise ValueError(f"Ambiguous test {role}. Confirm the signed schedule.")
    match = matches[0]
    if "-" in match[0]:
        return date.fromisoformat(match[0])
    month, day = match[0].lower().split()
    value = date(start.year, MONTHS[month], int(day))
    if value < start - timedelta(days=180):
        value = value.replace(year=start.year + 1)
    return value


def trial_price(text):
    per_arm = re.search(AMOUNT + r"(?: of media)?(?:-| )(?:per|for each)[ -]arm", text, re.I)
    if not per_arm:
        return None
    fees = re.findall(AMOUNT + r" (?:one[ -]time )?setup\b|\bsetup(?: fee| charge)? (?:is|of) "
                      + AMOUNT, text, re.I)
    free = re.search(r"\bno setup\b", text, re.I)
    if re.search(r"\bsetup\b", text, re.I) and len(fees) + bool(free) != 1:
        raise ValueError("Missing or ambiguous setup fee")
    setup = Decimal(fees[0][0] or fees[0][1]) if fees else Decimal(0)
    price = Decimal(per_arm[1])
    return {"media_per_arm_usd": float(price), "setup_fee_usd": float(setup),
            "estimated_cost_usd": float(price * 2 + setup)}


def enrollment(text):
    need = re.search(r"(?:book|needs|takes) (\d+)", text)
    daily = re.search(r"(\d+) (?:assigned )?per arm (?:per|each) day", text)
    available = re.search(r"(\d+) (?:approved unique users|available) per arm", text)
    if not (need and daily and available):
        return None
    return int(need[1]), int(daily[1]), int(available[1])


def signed_slots(note, start, deadline, balance):
    lag = re.search(r"(\w+) (?:more )?days? after delivery", note, re.I)
    if not lag or not (lag[1].isdigit() or lag[1].lower() in WORDS):
        return []
    review_days = int(lag[1]) if lag[1].isdigit() else WORDS.index(lag[1].lower())
    offers = []
    for sentence in re.split(r"(?<=\.)\s+", note):
        total = re.search(r"(\w+) costs " + AMOUNT + r" total", sentence)
        if total:
            offers.append((total[1], sentence, {"estimated_cost_usd": float(total[2])}))
    if not offers and trial_price(note):
        offers.append(("Quoted placement", note, trial_price(note)))

    slots = []
    for name, terms, price in offers:
        details = enrollment(terms.lower())
        if not details:
            continue
        need, daily, available = details
        if need <= 0:
            raise ValueError("Each arm needs a positive minimum enrollment")
        days = ceil(need / daily) if daily else None
        result = start + timedelta(days=days + review_days) if days and start else None
        slot = dict(price, name=name, required_per_arm=need, daily_per_arm=daily,
                    approximate_mde_pp=round(100 * (1.96 + 0.84) * sqrt(0.5 / need), 1),
                    available_per_arm=available, fits_inventory=available >= need and daily > 0,
                    start_date=start.isoformat() if start else None, delivery_days=days, review_days=review_days,
                    result_date=result.isoformat() if result else None,
                    fits_budget=price["estimated_cost_usd"] <= balance)
        if deadline:
            slot.update(deadline=deadline.isoformat(), fits_deadline=bool(result and result <= deadline))
        slot["feasible"] = (start is not None and slot["fits_budget"] and slot["fits_inventory"]
                            and slot.get("fits_deadline", True))
        slots.append(slot)
    return slots


def assess_trial(request, evidence, balance):
    """Use the active dated quote in preference to stale estimates in the narrative."""
    question = request["question"]
    fields = {"available_for_test_usd": balance}
    for limit in sorted(evidence["active_limits"], key=lambda x: (x["effective_on"], x["reported_on"]), reverse=True):
        note = limit["reason"]
        if "after delivery" not in note.lower() or "per arm" not in note.lower():
            continue
        today = date.fromisoformat(request["as_of"])
        start = read_date(note, today, "start")
        deadline = read_date(question, today, "deadline")
        slots = signed_slots(note, max(start, today) if start else None, deadline, balance)
        if not slots:
            continue
        best = max(slots, key=lambda s: (s["feasible"], s.get("fits_deadline", True),
                                         s["fits_budget"], s["required_per_arm"]))
        fields.update(best, slots=slots, quote_id=limit["limit_id"],
                      selected_slot=best["name"] if best["feasible"] else None)
        return fields

    price = trial_price(question)
    if price:
        fields.update(price, fits_budget=price["estimated_cost_usd"] <= balance)
    return fields


def trial_conclusion(fields):
    if "estimated_cost_usd" not in fields:
        return ""
    cost = fields["estimated_cost_usd"]
    balance = fields["available_for_test_usd"]
    if fields.get("slots"):
        parts = []
        for slot in fields["slots"]:
            shortfall = slot["required_per_arm"] - slot["available_per_arm"]
            days = slot["delivery_days"]
            outcome = (f"{slot['name']} costs ${slot['estimated_cost_usd']:g} for both arms and needs "
                       f"{slot['required_per_arm']} per arm.")
            if not slot["start_date"]:
                outcome += " Confirm the start date before promising a result."
            elif days:
                outcome += (f" From {slot['start_date']}, allow {days} day{'s' if days != 1 else ''} "
                            f"for delivery and {slot['review_days']} for review. "
                            f"Earliest result at full enrollment is {slot['result_date']}.")
            else:
                outcome += " Daily enrollment is unavailable. Secure a delivery slot before setting a result date."
            if shortfall > 0:
                outcome += f" Add {shortfall} unique eligible participants per arm."
            if slot["result_date"] and not slot.get("fits_deadline", True):
                outcome += f" This misses {slot['deadline']}. Move the review or start earlier."
            if not slot["fits_budget"]:
                outcome += f" The remaining ${balance:g} falls short."
            parts.append(outcome)
        selection = fields["selected_slot"]
        parts.append(f"Choose {selection}." if selection else "Defer the test under the current terms.")
        parts.append(
            f"At {fields['required_per_arm']} per arm, the illustrative minimum detectable difference "
            f"is about {fields['approximate_mde_pp']:.1f} percentage points for a binary response "
            "(50% baseline, two-sided 5% level, 80% power, normal approximation). "
            "Treat this as a pilot. Recheck power at the actual baseline before scaling."
        )
        return " ".join(parts)
    gap = round(balance - cost, 2)
    note = f"${gap:g} spare" if gap >= 0 else f"${-gap:g} short"
    return (f"Two arms plus fees cost ${cost:g} against ${balance:g} left ({note}). "
            f"Each arm could receive ${max(0, balance - fields['setup_fee_usd']) / 2:.2f} after fees.")
