"""Compare a parsed claim with regulator data and show the working.

The result describes one claim and one source of evidence. It never says that a company is greenwashing.
"""
from dataclasses import asdict, dataclass

CHANGE_OK, CHANGE_CLOSE = 0.015, 0.04  # 1.5 and 4 percentage points
AMOUNT_OK, AMOUNT_CLOSE = 0.02, 0.05  # 2% and 5% of the regulator's figure


@dataclass
class Verdict:
    label: str  # supported, close, contradicted, target met, target missed, too early, unverifiable
    reason: str
    working: str = ""
    sources: tuple = ()

    def as_dict(self):
        return asdict(self)


def _grade(gap, ok, close):
    return "supported" if gap <= ok else "close" if gap <= close else "contradicted"


def check(claim, regulator, name):
    if claim.problems:
        return Verdict("unverifiable", "The claim " + "; it also ".join(claim.problems) + ".")
    which = "scope " + " + ".join(map(str, claim.scopes))
    if claim.kind == "amount":
        now = regulator.get(name, claim.year)
        if not now:
            return Verdict("unverifiable", f"No regulator record for FY{claim.year}.")
        actual = now.total(claim.scopes)
        gap = abs(claim.value - actual) / actual
        return Verdict(_grade(gap, AMOUNT_OK, AMOUNT_CLOSE), f"The regulator's figure differs by {gap:.1%}.",
                       f"claimed {claim.value:,.0f} t; regulator {which} FY{claim.year}: {actual:,.0f} t", (now.file,))

    start = regulator.get(name, claim.base)
    if not start or not start.total(claim.scopes):
        return Verdict("unverifiable", f"No regulator record for the starting year FY{claim.base}.")
    early = claim.kind == "target" and claim.year > (regulator.latest_year(name) or 0)
    year = regulator.latest_year(name) if early else claim.year
    now = regulator.get(name, year)
    if not now:
        return Verdict("unverifiable", f"No regulator record for FY{year}.")
    change = now.total(claim.scopes) / start.total(claim.scopes) - 1
    working = (f"regulator {which}: {start.total(claim.scopes):,.0f} t in FY{claim.base}, "
               f"{now.total(claim.scopes):,.0f} t in FY{year}, a change of {change:+.1%}")
    sources = (start.file, now.file)
    if early:
        return Verdict("too early", f"The deadline is FY{claim.year}. Change so far is {change:+.1%} "
                                    f"against a target of {claim.value:+.1%}.", working, sources)
    if claim.kind == "target":
        met = change <= claim.value if claim.value < 0 else change >= claim.value
        return Verdict("target met" if met else "target missed", f"Target {claim.value:+.1%}, result {change:+.1%}.",
                       working, sources)
    gap = abs(change - claim.value)
    return Verdict(_grade(gap, CHANGE_OK, CHANGE_CLOSE),
                   f"Claimed {claim.value:+.1%}, regulator data gives {change:+.1%}.", working, sources)
