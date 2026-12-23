"""Rules that pass or drop a post by what its first line states about place, engagement and pay.

The rules are code; the values they compare with are settings, in `settings.py`. Each verdict
carries its reason, so a dropped post can be checked by reading why it was dropped.
"""
import re
from dataclasses import dataclass, field

from . import settings

# Regions other than the user's that limit remote work wherever the first line names them.
OTHER_REGIONS = ["usa", "u.s.", "united states", "canada", "americas", "latam", "north america",
                 "south america", "brazil", "mexico", "india", "apac", "asia", "australia",
                 "japan", "singapore", "china", "new zealand", "east coast", "west coast"]
# Short words that name a region only beside "remote": "Remote (US)", not "join us".
NEAR_REMOTE_REGIONS = ["us", "amer", "est", "pst", "et", "pt", "au"]
NEAR_WORDS_AFTER, NEAR_WORDS_BEFORE = 5, 3
SEEKER_MARKS = ["seeking work", "location:"]
NOT_REMOTE = re.compile(r"\b(not|no|non)[- ]remote\b|\bremote\s*:\s*no\b", re.I)

SYMBOLS = {"$": "USD", "US$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY", "CA$": "CAD", "C$": "CAD"}
CODES = "USD|EUR|GBP|CHF|CAD|JPY"
AMOUNT = re.compile(
    rf"(?P<c0>(?:{CODES})\s?)?(?P<c1>CA\$|C\$|US\$|[$€£¥])?\s?"
    rf"(?P<n>\d+(?:[.,]\d+)*)\s?(?P<m>[kKmM])?(?![\w%])\s?(?P<c2>{CODES}|[€£])?")
RANGE_GAP = re.compile(r"\s*(?:-|–|—|to)\s*", re.I)
HOURLY = re.compile(r"\s*(?:/|per\s)\s*(?:h|hr|hour)\b", re.I)
MONTHLY = re.compile(r"\s*(?:/|per\s|a\s)\s*(?:mo|month)\b", re.I)
MULTIPLIERS = {"k": 1_000, "m": 1_000_000}
ANNUAL_EUR = (10_000, 1_000_000)  # amounts outside this range are not a yearly pay


@dataclass
class Verdict:
    passed: bool
    reason: str
    marks: list = field(default_factory=list)


def mentions(text, terms):
    """The terms that appear in the text as whole words, ignoring case."""
    low = text.lower()
    return [t for t in terms if re.search(rf"(?<![a-z]){re.escape(t)}(?![a-z])", low)]


def is_remote(head):
    return bool(re.search(r"\bremote\b", head, re.I)) and not NOT_REMOTE.search(head)


def near_remote(head):
    """The words around each "remote" in its part of the first line: those in a bracket after
    it, the next few, and the few before it. Separately, since an office named before "remote",
    as in "Athens, Greece / REMOTE", does not limit where the remote work can be done."""
    before, after = [], []
    for part in head.split("|"):
        for match in re.finditer(r"\bremote\b", part, re.I):
            rest = part[match.end():]
            bracket = re.match(r"\s*[(\[]([^)\]]*)", rest)
            after.append((bracket.group(1) + " " if bracket else "")
                         + " ".join(rest.split()[:NEAR_WORDS_AFTER]))
            before.append(" ".join(part[:match.start()].split()[-NEAR_WORDS_BEFORE:]))
    return " ".join(before), " ".join(after)


def limited_elsewhere(head):
    """Whether the first line limits its remote work to a region other than the user's."""
    before, after = near_remote(head)
    return bool(mentions(head, OTHER_REGIONS)
                or mentions(f"{before} {after}", NEAR_REMOTE_REGIONS)
                or mentions(after, settings.EUROPEAN_COUNTRIES))


def _number(text):
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", text):
        return float(re.sub(r"[.,]", "", text))
    return float(text.replace(",", "."))


def pay_top_eur(head):
    """The top of the yearly pay the first line states, in euros, or None when it states none."""
    found = list(AMOUNT.finditer(head))
    tokens = []
    for match in found:
        after = match["c2"] or ""
        currency = (SYMBOLS.get(match["c1"] or "") or (match["c0"] or "").strip()
                    or SYMBOLS.get(after) or after or None)
        hourly = bool(HOURLY.match(head, match.end()))
        months = 12 if MONTHLY.match(head, match.end()) else 1
        tokens.append({"value": _number(match["n"]) * months, "m": (match["m"] or "").lower(),
                       "currency": currency, "hourly": hourly, "start": match.start(),
                       "end": match.end()})
    # In "€100–140k" the first amount takes its multiplier and currency from the second.
    for first, second in zip(tokens, tokens[1:]):
        if RANGE_GAP.fullmatch(head[first["end"]:second["start"]]):
            first["m"] = first["m"] or second["m"]
            first["currency"] = first["currency"] or second["currency"]
            second["currency"] = second["currency"] or first["currency"]
    named = mentions(head, [c.lower() for c in CODES.split("|")])
    fallback = named[0].upper() if named else settings.DEFAULT_CURRENCY
    yearly = []
    for t in tokens:
        if t["hourly"] or not (t["m"] or t["currency"]):
            continue
        amount = t["value"] * MULTIPLIERS.get(t["m"], 1)
        eur = amount * settings.EUR_RATES.get(t["currency"] or fallback, 0)
        if ANNUAL_EUR[0] <= eur <= ANNUAL_EUR[1]:
            yearly.append(eur)
    return max(yearly) if yearly else None


def judge(head):
    """Pass or drop a post by its first line, with the reason and any marks for the user."""
    if mentions(head, SEEKER_MARKS):
        return Verdict(False, "a post by someone seeking work")
    excluded = mentions(head, settings.EXCLUDED_ENGAGEMENTS)
    if excluded:
        return Verdict(False, f"engagement: {excluded[0]}")
    contract = bool(mentions(head, settings.CONTRACT_WORDS))

    remote = is_remote(head)
    home = mentions(head, settings.HOME_PLACES)
    european = mentions(head, settings.EUROPEAN_COUNTRIES)
    marks = []
    if remote and mentions(head, settings.OPEN_REGIONS):
        place = "remote, open to the user's region"
    elif len(european) >= settings.EUROPEAN_COUNTRIES_MIN:
        place = "several European countries"
    elif home:
        place = "names a home place"
    elif remote and not limited_elsewhere(head):
        place = "remote"
        marks.append("region unstated")
    elif remote:
        return Verdict(False, "remote, limited to another region")
    else:
        return Verdict(False, "onsite or hybrid outside the user's places")

    top = pay_top_eur(head)
    if top is None:
        if place == "names a home place" and settings.HOME_REQUIRES_PAY:
            return Verdict(False, "names a home place and states no pay")
        if not settings.KEEP_UNSTATED_PAY:
            return Verdict(False, "states no pay")
        marks.append("pay unstated")
    else:
        floor = settings.PAY_FLOOR_CONTRACT if contract else settings.PAY_FLOOR_EMPLOYMENT
        if top < floor:
            return Verdict(False, f"pay up to €{top:,.0f}, below the floor of €{floor:,}")
        marks.append(f"pay up to €{top:,.0f}")
    if contract:
        marks.append("contract")
    return Verdict(True, place, marks)
