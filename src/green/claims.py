"""Turn the wording of an emissions claim into something that can be calculated."""
import re
from dataclasses import dataclass, field

NUMBER_WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}
PERCENT = re.compile(r"\b(\d+(?:\.\d+)?|" + "|".join(NUMBER_WORDS) + r")\s*(?:%|per ?cent\b)", re.I)
TONNES = re.compile(r"\b(\d[\d,]*(?:\.\d+)?)\s*(kt|mt|million tonnes|tonnes|t)\b(?:\s*(?:of\s+)?co2(?:-?e)?)?", re.I)
UNIT = {"kt": 1e3, "mt": 1e6, "million tonnes": 1e6, "tonnes": 1, "t": 1}
DOWN = r"reduc\w*|lower\w*|decreas\w*|fell|fallen|cut|down|declin\w*"
UP = r"increas\w*|higher|rose|risen|up|grew|growth"
YEAR = r"(?:FY\s?|financial year\s+)?(20\d\d|\d\d)\b"
BASE = re.compile(r"(?:compared (?:to|with)|against|versus|vs\.?|relative to|since|from|on)\s+(?:an?\s+|our\s+|the\s+|its\s+)?"
                  r"(?:FY\s?|financial year\s+)(20\d\d|\d\d)\b", re.I)
FY = re.compile(r"\b(?:FY\s?|financial year\s+)(20\d\d|\d\d)\b", re.I)
DEADLINE = re.compile(r"\bby\s+(?:the end of\s+)?(?:FY\s?(20\d\d|\d\d)|(20\d\d))\b", re.I)
TARGET = re.compile(r"\b(target|aim|ambition|goal|commit\w*|will|plan(?:s|ned)?|at least|intend\w*)\b", re.I)
PAST = re.compile(r"\b(reduced|decreased|lowered|cut|fell|fallen|increased|rose|risen|grew|was|were|has|have)\b", re.I)
ACHIEVED = re.compile(r"(?<!target of )(?<!goal of )achiev(?:ed|ing)\s+an?\s+(\d+(?:\.\d+)?)\s*(?:%|per cent)", re.I)


@dataclass
class Claim:
    kind: str                      # "change", "amount" or "target"
    value: float                   # signed fraction for change and target, tonnes for amount
    scopes: tuple = ()
    base: int | None = None
    year: int | None = None
    problems: list = field(default_factory=list)  # reasons it cannot be compared with regulator data


def full_year(text):
    return int(text) if len(text) == 4 else 2000 + int(text)


def scopes_in(text):
    """'Scope 1, 2 and 3' and 'Scope 1 and Scope 2' both give every scope that is named."""
    found = set()
    for m in re.finditer(r"scopes?\s*([123](?:\s*(?:,|and|&|\+)\s*(?:scope\s*)?[123])*)", text, re.I):
        found |= {int(d) for d in re.findall(r"[123]", m[1])}
    return tuple(sorted(found))


def parse(text, report_year, segments=()):
    """Return the claims in one sentence. Sentences that are not about emissions give none."""
    if not re.search(r"scope\s*[123]|emission", text, re.I):
        return []
    scopes, problems = scopes_in(text), []
    if not scopes:
        problems.append("does not say which emission scopes it covers")
    if 3 in scopes:
        problems.append("includes scope 3, which the regulator does not collect")
    if re.search(r"\bequity\b", text, re.I):
        problems.append("uses an equity-share boundary, not operational control")
    if re.search(r"intensity|per (?:tonne|mwh|unit|tj)", text, re.I):
        problems.append("is about emissions intensity, not total emissions")
    # "... following the closure of Bayswater" gives a cause. The figure is still about the whole company.
    subject = re.split(r"\b(?:following|driven by|due to|because of)\b", text, flags=re.I)[0].lower()
    if any(s.lower() in subject for s in segments):
        problems.append("is about one part of the business")

    base = BASE.search(text)
    base = full_year(base[1]) if base else None
    deadline = DEADLINE.search(text)
    deadline = full_year(deadline[1] or deadline[2]) if deadline else None
    years = [full_year(y) for y in FY.findall(text)]
    current = next((y for y in years if y != base and y != deadline), None) or report_year
    out = []

    achieved = ACHIEVED.search(text)
    percents = [achieved] if achieved else list(PERCENT.finditer(text))
    # "17% reduction by FY24" with no past-tense verb states an aim, not a result. Reading an aim as a
    # result could wrongly mark an honest claim as contradicted.
    is_target = not achieved and deadline and (
        TARGET.search(text) or deadline > report_year or not PAST.search(text))
    if percents:
        m = percents[0]
        size = NUMBER_WORDS.get(m[1].lower())
        size = (float(m[1]) if size is None else size) / 100
        # The closest direction word decides whether emissions went up or down.
        near = [(min(abs(w.start() - m.start()), abs(w.end() - m.start())), sign)
                for pattern, sign in ((DOWN, -1), (UP, 1)) for w in re.finditer(rf"\b(?:{pattern})\b", text, re.I)]
        if near:
            notes = list(problems)
            if base is None:
                notes.append("gives no starting year to compare with")
            out.append(Claim("target" if is_target else "change", min(near)[1] * size, scopes, base,
                             deadline if is_target else current, notes))
    amount = TONNES.search(text)
    said_as_total = re.search(r"emissions\s+(?:were|was|of|totalled|are)\b", text, re.I)
    if amount and said_as_total and not is_target:
        out.append(Claim("amount", float(amount[1].replace(",", "")) * UNIT[amount[2].lower()], scopes, None, current,
                         list(problems)))
    return out
