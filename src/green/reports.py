"""Read report PDFs into sentences and passages, keeping the page number of each."""
import json
import re
from dataclasses import asdict, dataclass

import pymupdf

from .config import ARTIFACTS, DATA, companies

SUPERSCRIPT = 1  # pymupdf flag. Footnote marks are dropped, or "FY24" with note 4 reads as "FY244".
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z“‘\"(])")


@dataclass
class Sentence:
    company: str
    report: str
    year: int
    page: int
    text: str


def page_blocks(page):
    for block in page.get_text("dict")["blocks"]:
        spans = [s for line in block.get("lines", []) for s in line["spans"] + [{"text": " ", "flags": 0}]]
        text = "".join(" " if s["flags"] & SUPERSCRIPT else s["text"] for s in spans)
        text = re.sub(r"\s+", " ", text.replace("\u00ad", "")).strip()
        if text:
            yield text


def split_sentences(text):
    for part in re.split(r"\s*[•\uf0b7]\s*", text):
        yield from (s.strip() for s in SENTENCE_END.split(part) if s.strip())


def read_reports(use_cache=True):
    cache = ARTIFACTS / "sentences.jsonl"
    if use_cache and cache.exists():
        return [Sentence(**json.loads(line)) for line in cache.read_text(encoding="utf-8").splitlines()]
    out = []
    for company, info in companies().items():
        for report in info["reports"]:
            with pymupdf.open(DATA / "reports" / report["file"]) as pdf:
                for number, page in enumerate(pdf, 1):
                    for block in page_blocks(page):
                        out += [Sentence(company, report["file"], report["year"], number, s) for s in split_sentences(block)]
    ARTIFACTS.mkdir(exist_ok=True)
    cache.write_text("\n".join(json.dumps(asdict(s), ensure_ascii=False) for s in out), encoding="utf-8")
    return out


def passages(sentences, size=90, overlap=1):
    """Group sentences into passages of about `size` words, never crossing a page."""
    out, current = [], []

    def flush():
        if current:
            out.append(Sentence(**{**asdict(current[0]), "text": " ".join(s.text for s in current)}))

    for s in sentences:
        new_page = current and (s.report, s.page) != (current[0].report, current[0].page)
        if new_page or sum(len(c.text.split()) for c in current) >= size:
            flush()
            current = [] if new_page else current[-overlap:]
        current.append(s)
    flush()
    return out
