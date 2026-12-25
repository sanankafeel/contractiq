"""Rule-based baseline: regular expressions only, no AI.

It exists so we can show what the language model adds. It also keeps the app
usable when there is no internet connection or API key.
"""

import re
from calendar import monthrange
from datetime import date, datetime, timedelta

from .schema import Deadline, Extraction, FieldResult, Obligation

MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DATE = rf"(?:\d{{1,2}}(?:st|nd|rd|th)?(?: day of)? (?:{MONTHS}),? \d{{4}}|(?:{MONTHS}) \d{{1,2}},? \d{{4}}|\d{{1,2}}[/-]\d{{1,2}}[/-]\d{{4}})"
MONEY = r"(?:PKR|Rs\.?)\s*(\d[\d,]*)"
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "fifteen": 15, "thirty": 30, "sixty": 60, "ninety": 90}
NOTHING = FieldResult(value=None, quote=None)


def parse_date(text: str) -> date | None:
    text = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", text).replace(" day of", "").replace(",", "")
    for pattern in ("%d %B %Y", "%B %d %Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            pass
    return None


def add_months(day: date, months: int) -> date:
    index = day.month - 1 + months
    year, month = day.year + index // 12, index % 12 + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def sentences(text: str) -> list[str]:
    text = re.sub(r"(?m)^\d{1,2}\. (?=[A-Z])", "\n\n", text)  # each numbered clause starts a new block
    return [line for block in text.split("\n\n") for line in split_block(block)]


def split_block(block: str) -> list[str]:
    flat = " ".join(block.split())
    # Do not split after a short form ("Mr. Khan", "Rs. 500", "No. 2").
    parts = re.split(r"(?<!\bMr\.)(?<!\bMrs\.)(?<!\bMs\.)(?<!\bRs\.)(?<!\bNo\.)(?<=[.;])\s+(?=[A-Z0-9(])", flat)
    return [s.strip() for s in parts if s.strip()]


def first(lines: list[str], pattern: str, convert) -> FieldResult:
    for line in lines:
        match = re.search(pattern, line, re.IGNORECASE)
        if match and (value := convert(match)):
            return FieldResult(value=value, quote=line)
    return NOTHING


def money(match) -> str:
    return (match.group(1) or match.group(2)).replace(",", "")


def iso(match) -> str | None:
    day = parse_date(match.group(1))
    return day.isoformat() if day else None


def notice(match) -> str:
    count = match.group(1).lower()
    return f"{NUMBER_WORDS.get(count, count)} {match.group(2).lower()}s"


def parties(lines: list[str]) -> FieldResult:
    name = r"(?:Mr\.|Mrs\.|Ms\.) ([A-Z][a-z]+(?: [A-Z][a-z]+)+)"
    for line in lines:
        landlord = re.search(name + r"[^.;]*?Landlord", line)
        tenant = re.search(r"\b(?:and|to) " + name + r"[^.;]*?Tenant", line)
        if landlord and tenant:
            return FieldResult(value=f"{landlord.group(1)}; {tenant.group(1)}", quote=line)
    return NOTHING


def renewal(lines: list[str]) -> FieldResult:
    rules = [("automatic", r"automatically renew|renew(?:ed|s)? automatically"),
             ("no renewal", r"not be renewed|no renewal"),
             ("by agreement", r"renew\w*.*(?:mutual|agree|consent)"),
             ("tenant option", r"tenant may renew|option to renew")]
    for value, pattern in rules:
        found = first(lines, pattern, lambda _: value)
        if found.value:
            return found
    return NOTHING


def extract(text: str) -> Extraction:
    lines = sentences(text)
    obligations = []
    for line in lines:
        match = re.search(r"\bThe (Tenant|Landlord) (?:shall|must|agrees to|will) (.+)", line)
        if match:
            obligations.append(Obligation(party=match.group(1), duty=match.group(2).rstrip(".;"), quote=line))
    deadlines = []
    for line in lines:
        match = re.search(r"((?:on or before|by) the \d+(?:st|nd|rd|th)? (?:day )?of (?:each|every) \w+(?: \w+)?|within \w+ (?:\(\d+\) )?(?:days|months)[^,.;]*)", line, re.IGNORECASE)
        if match:
            deadlines.append(Deadline(what=line.split(match.group(1))[0].strip(" ,") or line, when=match.group(1), quote=line))
    return Extraction(
        parties=parties(lines),
        property=first(lines, r"(?:property|premises|house|flat|apartment|portion) (?:(?:situated |located )?at|is|are|:) ((?-i:[A-Z])[^.;(]+)", lambda m: m.group(1).strip(" ,")),
        monthly_rent=first(lines, r"rent\b.*?" + MONEY + r"|" + MONEY + r"[^.;]*\brent\b", money),
        security_deposit=first(lines, r"(?:security|deposit)\b.*?" + MONEY + r"|" + MONEY + r"[^.;]*\b(?:security|deposit)\b", money),
        start_date=first(lines, rf"(?:commenc\w+|start\w*|begin\w*|from)\b.*?({DATE})", iso),
        end_date=first(lines, rf"(?:end\w*|expir\w+|until|to)\b (?:on )?({DATE})", iso),
        notice_period=first(lines, r"(\w+) ?(?:\(\d+\))? (day|month)s?'? (?:prior |advance |written )*notice", notice),
        renewal_terms=renewal(lines),
        obligations=obligations,
        deadlines=deadlines,
    )


def notice_deadline(end: str, period: str) -> str | None:
    """Last day to give notice so that it runs out on the end date."""
    match = re.fullmatch(r"(\d+) (day|month)s?", period.strip().lower())
    try:
        day = date.fromisoformat(end)
    except ValueError:
        return None
    if not match:
        return None
    count = int(match.group(1))
    return (day - timedelta(days=count) if match.group(2) == "day" else add_months(day, -count)).isoformat()
