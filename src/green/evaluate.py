"""Produce every number in the README and write it to results/metrics.json."""
import collections
import json
import random
import re

import numpy as np

from .answer import quote_answer
from .claims import parse
from .config import RESULTS, companies
from .detector import detect, train_and_test
from .questions import QUESTIONS
from .regulator import Regulator
from .reports import passages, read_reports
from .retrieval import Retriever
from .verify import check

TEMPLATES = [
    "Our Scope 1 and 2 emissions {verb} by {pct}% in FY{end} compared to a FY{start} baseline.",
    "Total Scope 1 and Scope 2 emissions were {pct} per cent {comparative} than in the prior period, {verb} since FY{start}.",
    "Compared with FY{start}, combined scope 1 and scope 2 emissions {verb} {pct}% in FY{end}.",
    "In FY{end} the group achieved a {pct}% {noun} in Scope 1 and 2 emissions against our FY{start} baseline.",
]


def made_up_claims(regulator, n=1000, seed=0):
    """Sentences about real companies and real figures. Half are true. Half are wrong by 6 to 25 points."""
    rng, records = random.Random(seed), regulator.records
    names = sorted({name for name, _ in records})
    out = []
    while len(out) < n:
        name = rng.choice(names)
        years = sorted(y for m, y in records if m == name)
        if len(years) < 2:
            continue
        start, end = sorted(rng.sample(years, 2))
        a, b = records[name, start].total((1, 2)), records[name, end].total((1, 2))
        if not a:
            continue
        change = 100 * (b / a - 1)
        true = len(out) % 2 == 0
        said = change if true else change + rng.choice((-1, 1)) * rng.uniform(6, 25)
        if not 1 <= abs(change) <= 90 or not 1 <= abs(said) <= 99:
            continue
        down = said < 0
        text = rng.choice(TEMPLATES).format(
            verb="decreased" if down else "increased", comparative="lower" if down else "higher",
            noun="reduction" if down else "increase", pct=f"{abs(said):.{rng.randint(0, 1)}f}", start=start % 100, end=end % 100)
        out.append((name, end, text, true))
    return out


def test_verifier(regulator):
    counts = collections.Counter()
    for name, end, text, true in made_up_claims(regulator):
        found = parse(text, end)
        label = check(found[0], regulator, name).label if found else "not parsed"
        counts["true" if true else "false", label] += 1
    return {kind: {label: c for (k, label), c in sorted(counts.items()) if k == kind} for kind in ("true", "false")}


def test_search(retriever):
    out = {}
    for mode in ("keyword", "meaning", "hybrid"):
        ranks = []
        for company, question, pattern in QUESTIONS:
            hits = retriever.search(question, company, 10, mode)
            ranks.append(next((i for i, (p, _) in enumerate(hits, 1) if re.search(pattern, p.text)), None))
        r = np.array([x or np.inf for x in ranks])
        out[mode] = {"hit@1": round(float((r <= 1).mean()), 3), "hit@5": round(float((r <= 5).mean()), 3),
                     "mrr@10": round(float((1 / r).mean()), 3)}
    quoted = [[bool(re.search(p, q["text"])) for q in quote_answer(retriever, question, retriever.search(question, c, 5))]
              for c, question, p in QUESTIONS]
    out["answer in first quote"] = round(sum(q[:1] == [True] for q in quoted) / len(QUESTIONS), 3)
    out["answer in first two quotes"] = round(sum(any(q) for q in quoted) / len(QUESTIONS), 3)
    out["questions"] = len(QUESTIONS)
    return out


def read_real_claims(sentences, regulator):
    known, labels, reasons, rows = companies(), collections.Counter(), collections.Counter(), {}
    for s in sentences:
        info = known[s.company]
        for c in parse(s.text, s.year, info["segments"]):
            v = check(c, regulator, info["regulator_name"])
            labels[v.label] += 1
            if v.label == "unverifiable":
                reasons.update(c.problems or [v.reason])
                continue
            key = (s.company, c.kind, round(c.value, 4), c.base, c.year)
            row = rows.setdefault(key, {"company": s.company, "kind": c.kind, "claimed": c.value, "scopes": c.scopes,
                                        "base_year": c.base, "year": c.year, "pages": [], **v.as_dict()})
            row["pages"] = sorted({*row["pages"], s.page})
    return {"labels": dict(labels), "why_unverifiable": dict(reasons.most_common()), "checked": list(rows.values())}


def main():
    report = {"detector": train_and_test()}
    regulator, sentences = Regulator(), read_reports()
    prose = [s for s in sentences if 8 <= len(s.text.split()) <= 80]
    is_claim, _ = detect([s.text for s in prose])
    report["reports"] = {"pages": len({(s.report, s.page) for s in sentences}), "sentences": len(prose),
                         "flagged_as_claims": int(is_claim.sum())}
    chunks = passages(sentences)
    report["search"] = {"passages": len(chunks), **test_search(Retriever(chunks))}
    report["verifier_on_generated_sentences"] = test_verifier(regulator)
    report["emissions_claims_in_reports"] = read_real_claims(sentences, regulator)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
