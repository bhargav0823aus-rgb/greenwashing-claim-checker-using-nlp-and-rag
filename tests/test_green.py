import json
import threading
import urllib.error
import urllib.request

import pymupdf
import pytest

from green.answer import answer, ungrounded
from green.claims import parse, scopes_in
from green.regulator import Regulator
from green.reports import Sentence, page_blocks, passages, split_sentences
from green.retrieval import Retriever
from green.server import App, make_server
from green.verify import check

HEAD = "Organisation name,Identifying details,Total scope 1 emissions (t CO2-e),Total scope 2 emissions (t CO2-e),Net,Notes\n"


@pytest.fixture
def regulator(tmp_path):
    for years, one, two in (("2018-19", "900,000", "100,000"), ("2022-23", "800,000", "100,000"), ("2023-24", "700,000", "50,000")):
        (tmp_path / f"corporate_{years}.csv").write_text(f'\ufeff{HEAD}ACME LTD,1,"{one}","{two}","5",-\n', encoding="utf-8")
    return Regulator(tmp_path)


def verdict(text, regulator, segments=()):
    return [check(c, regulator, "Acme Ltd").label for c in parse(text, 2024, segments)]


def test_regulator_reads_commas_and_byte_order_mark(regulator):
    assert regulator.get("acme ltd", 2019).total((1, 2)) == 1_000_000
    assert regulator.latest_year("Acme Ltd") == 2024


@pytest.mark.parametrize("text, expected", [
    ("Scope 1 and 2 emissions reduced by 25% in FY24 compared to a FY19 baseline.", ["supported"]),
    ("Scope 1 and 2 emissions reduced by 28% in FY24 compared to a FY19 baseline.", ["close"]),
    ("Scope 1 and 2 emissions reduced by 40% in FY24 compared to a FY19 baseline.", ["contradicted"]),
    ("Scope 1 and 2 emissions increased by 25% in FY24 compared to a FY19 baseline.", ["contradicted"]),
    ("Total Scope 1 and Scope 2 emissions were 750 kt CO2-e, a decrease of 17 per cent compared to FY23.", ["supported"] * 2),
    ("Total Scope 1 and 2 emissions were 500 kt CO2-e.", ["contradicted"]),
    ("We will reduce Scope 1 and 2 emissions by 50% by FY35 against a FY19 baseline.", ["too early"]),
    ("We aim to reduce Scope 1 and 2 emissions by 20% by FY24 against a FY19 baseline.", ["target met"]),
    ("We aim to reduce Scope 1 and 2 emissions by 30% by FY24 against a FY19 baseline.", ["target missed"]),
    ("Scope 1, 2 and 3 emissions fell 25% compared to FY19.", ["unverifiable"]),
    ("Scope 1 equity emissions fell 25% compared to FY19.", ["unverifiable"]),
    ("Scope 1 and 2 emissions intensity fell 25% compared to FY19.", ["unverifiable"]),
    ("Scope 1 and 2 emissions fell 25%.", ["unverifiable"]),
    ("Our emissions fell 25% compared to FY19.", ["unverifiable"]),
    ("Revenue rose 25% compared to FY19.", []),
])
def test_verdicts(text, expected, regulator):
    assert verdict(text, regulator) == expected


@pytest.mark.parametrize("text, expected", [
    # Wordings that an earlier version misread as failed results. They are targets that were beaten.
    ("We exceeded our target of achieving a 17% reduction in Scope 1 and 2 emissions against a FY19 baseline, "
     "achieving a 25% reduction.", ["supported"]),
    ("Achieve a reduction of at least 17% in Scope 1 and 2 emissions against a FY19 baseline by FY24.", ["target met"]),
    ("Emissions reduction in Scope 1 and 2 emissions against a FY19 baseline 17% by FY24", ["target met"]),
])
def test_targets_are_not_mistaken_for_results(text, expected, regulator):
    assert verdict(text, regulator) == expected


def test_part_of_the_business_is_not_compared_with_the_whole(regulator):
    assert verdict("Gas Division Scope 1 and 2 emissions fell 25% compared to FY19.", regulator, ["Gas Division"]) == ["unverifiable"]


def test_a_cause_is_not_mistaken_for_the_subject(regulator):
    text = "Scope 1 and 2 emissions fell 25% compared to FY19, following the closure of the Gas Division."
    assert verdict(text, regulator, ["Gas Division"]) == ["supported"]


def test_scopes():
    assert scopes_in("Scope 1, 2 and 3 emissions") == (1, 2, 3)
    assert scopes_in("Scope 1 and Scope 2 emissions") == (1, 2)
    assert scopes_in("our emissions") == ()


def test_footnote_marks_do_not_join_the_year():
    page = pymupdf.open().new_page()
    page.insert_htmlbox((50, 50, 400, 200), "<p>Lower by FY24<sup>4</sup> than before.</p>")
    assert "FY24 than" in " ".join(" ".join(page_blocks(page)).split())


SENTENCES = [Sentence("Acme", "r.pdf", 2024, page, text) for page, text in [
    (1, "The board met nine times during the year to consider strategy and risk."),
    (2, "Our wind farm at Hill End has a capacity of 300 MW and opened in May."),
    (3, "Scope 1 emissions fell because the coal plant closed."),
    (4, "Staff completed training on workplace safety and wellbeing."),
    (5, "Dividends of 40 cents per share were paid to shareholders.")]]


@pytest.fixture
def retriever():
    return Retriever(passages(SENTENCES), dims=4)


@pytest.mark.parametrize("mode", ["keyword", "meaning", "hybrid"])
def test_search_finds_the_right_page(retriever, mode):
    assert retriever.search("What is the capacity of the wind farm?", "Acme", 1, mode)[0][0].page == 2
    assert retriever.search("wind farm", "Other company", 1, mode) == []


def test_passages_stay_on_one_page():
    assert [p.page for p in passages(SENTENCES)] == [1, 2, 3, 4, 5]
    assert list(split_sentences("One thing. Another thing.")) == ["One thing.", "Another thing."]


def test_quotes_are_exact_and_cited(retriever):
    q = answer(retriever, "How big is the wind farm?", "Acme")["quotes"][0]
    assert q["page"] == 2 and q["text"] == SENTENCES[1].text


def test_written_answers_must_be_grounded(retriever):
    good = answer(retriever, "What is the wind farm capacity?", llm=lambda _: "It is 300 MW [1].")
    assert good["answer"] and good["citations"]["1"]["page"] == 2
    wrong_number = answer(retriever, "What is the wind farm capacity?", llm=lambda _: "It is 900 MW [1].")
    assert "answer" not in wrong_number and "900" in wrong_number["rejected"]
    assert ungrounded("It is big.", SENTENCES) == ["it cites no passage"]
    assert ungrounded("It is big [9].", SENTENCES) == ["it cites a passage that does not exist"]


def test_server(retriever, regulator):
    app = App(retriever, regulator, {"Acme": {"regulator_name": "ACME LTD"}})
    server = make_server(app, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"

    def post(path, body):
        try:
            with urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body).encode())) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    try:
        assert json.load(urllib.request.urlopen(base + "/health")) == {"status": "ok"}
        status, body = post("/check", {"company": "Acme", "year": 2024,
                                       "text": "Scope 1 and 2 emissions reduced by 25% compared to FY19."})
        assert status == 200 and body["checks"][0]["verdict"]["label"] == "supported"
        assert post("/ask", {"question": "wind farm capacity?", "company": "Acme"})[0] == 200
        assert post("/ask", {"question": "", "company": "Acme"})[0] == 400
        assert post("/ask", {"question": "x", "company": "Nobody"})[0] == 400
        assert post("/ask", ["not an object"])[0] == 400
        assert post("/nothing", {})[0] == 404
    finally:
        server.shutdown()
        server.server_close()
