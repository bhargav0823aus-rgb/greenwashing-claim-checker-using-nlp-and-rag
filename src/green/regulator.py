"""Emissions that companies report by law to Australia's Clean Energy Regulator (NGER scheme)."""
import csv
import re
from dataclasses import dataclass

from .config import DATA


@dataclass
class Record:
    name: str
    year: int  # financial year ending, so 2023-24 is 2024
    scope1: float
    scope2: float
    file: str

    def total(self, scopes):
        return sum({1: self.scope1, 2: self.scope2}[s] for s in scopes)


def _number(text):
    digits = re.sub(r"[^\d.]", "", text or "")
    return float(digits) if digits else None


class Regulator:
    def __init__(self, folder=None):
        self.records = {}
        for path in sorted((folder or DATA / "nger").glob("corporate_*.csv")):
            year = int(re.search(r"(\d{4})-\d\d", path.name)[1]) + 1
            with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
                for row in csv.DictReader(f):
                    row = {k.lower(): v for k, v in row.items() if k}
                    name = row["organisation name"].strip().upper()
                    one, two = (_number(row[f"total scope {i} emissions (t co2-e)"]) for i in (1, 2))
                    if one is not None and two is not None:
                        self.records[name, year] = Record(name, year, one, two, path.name)

    def get(self, name, year):
        return self.records.get((name.upper(), year))

    def latest_year(self, name):
        return max((y for n, y in self.records if n == name.upper()), default=None)
