import os
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("GREEN_DATA", ROOT / "data"))
ARTIFACTS, RESULTS = ROOT / "artifacts", ROOT / "results"


def companies():
    with open(ROOT / "companies.toml", "rb") as f:
        return tomllib.load(f)
