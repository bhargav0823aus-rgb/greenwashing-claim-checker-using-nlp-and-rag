# Is It Really Green?

Companies publish climate claims. Australian companies above a size limit must also report their emissions to the government. This project puts the two side by side.

It does three things:

1. **Finds claims** in sustainability and annual reports.
2. **Checks them** against Clean Energy Regulator data and shows the calculation.
3. **Answers questions** about the reports, with the page number for every quote.

It never says a company is greenwashing. It says what one claim states, what one source shows, and leaves the judgement to a person.

![How a claim is checked and a question is answered](images/how-it-works.png)

*The numbers are a real example from the results below.*

## What it found

Two FY2024 reports, 254 pages: AGL's annual report and Origin's sustainability report.

| Company | Claim | Pages | Result | Regulator data |
|---|---|---|---|---|
| AGL | Scope 1 and 2 emissions down 23.3% since FY19 | 5, 12, 35, 62 | Supported | −23.3% |
| AGL | Target: at least 17% down by FY24 | 62, 78 | Target met | −23.3% |
| AGL | Target: at least 52% down by FY35 | 62 | Too early to say | −29.0% by FY25 |
| Origin | Scope 1 and 2 emissions up 11% on FY23 | 11 | Supported | +11.6% |
| Origin | Scope 1 and 2 emissions of 17,756 kt | 11 | Supported | 17,765 kt |

Another 25 emissions claims **could not be checked** with this data. The most common reasons were no starting year (14), covering only part of the business (10), an equity-share boundary (8) and including scope 3 (7). A claim can have more than one reason.

## How well each part works

| Part | Test | Score |
|---|---|---|
| Claim detector | 265 held-out sentences labelled by experts | F1 **0.78** (95% interval 0.69 to 0.84), AUROC 0.94 |
| Search, keyword (BM25) | 24 hand-written questions | right passage first 58%, in top five 92% |
| Search, meaning (LSA) | same | 38%, 83% |
| Search, both combined | same | 50%, 92% |
| Quoted answer | same | answer in first quote 63%, in first two 71% |
| Claim checker | 1,000 generated sentences using real regulator figures | 500 of 500 true and 500 of 500 false ones judged correctly |

How to read these:

- Combining both kinds of search did **not** beat plain keywords here, so keywords are the default. With only 24 questions, small differences mean little.
- The perfect claim-checker score shows that the arithmetic is right. The sentences come from four templates in this repo, so it says nothing about unusual real-world wording.
- The claim parser was developed on the same two reports shown above. Expect more mistakes on a new company.

## A bug worth knowing about

An early version read "we exceeded our target of achieving a 17% reduction, achieving a 23.3% reduction" as a claim of 17%, and marked it **contradicted**. AGL had in fact beaten its target. For a tool like this, wrongly accusing someone is the worst mistake, so those sentences are now [tests](tests/test_green.py), and anything unclear is marked unverifiable.

## How it works

```
report PDFs ─► sentences with page numbers ─┬─► claim detector
                                            ├─► claim parser ─► checker ◄─ regulator data
                                            └─► passages ─► search ─► quotes with page numbers
                                                                 └─► language model (optional)
```

**The language model is optional.** Without one, answers are exact quotes. With one, the written answer is thrown away if it cites no passage, or contains a number that is not in the passages it cites. That check is tested with stand-in answers. It has not been measured with a real model.

## Code map

![Every file and function](docs/code-map.png)

Each box is a file. Orange boxes are the ones you run, and arrows show which file uses which. **[Read the full guide](docs/CODE_MAP.md)** for what each of the 45 functions, classes and methods does, why it is there, and what uses it.

## Run it

```bash
pip install -e .[dev]
python -m pytest
```

The tests need no data. For the rest, put these public files in `data/`, or set `GREEN_DATA` to their folder:

| Folder | What | Source |
|---|---|---|
| `reports/` | the PDFs named in [companies.toml](companies.toml) | links in that file |
| `nger/` | `corporate_2018-19.csv` to `corporate_2024-25.csv` | [Clean Energy Regulator](https://cer.gov.au), corporate emissions and energy data |
| `hf/` | `environmental_claims_{train,validation,test}.parquet` | [climatebert/environmental_claims](https://huggingface.co/datasets/climatebert/environmental_claims) |

```bash
green evaluate      # trains the detector and reproduces every number above
green ask "What cut in emissions is AGL aiming for by FY35?" --company AGL
green check "Scope 1 and 2 emissions fell 23.3% compared to FY19." --company AGL
green serve         # JSON API on 127.0.0.1:8000
```

To use a language model, set `GREEN_LLM_URL` to any server with an OpenAI-style API, such as LM Studio or Ollama. With a hosted service, report passages and your questions leave your computer.

## Limits

- Two companies and one year of reports.
- Regulator data covers scope 1 and 2 in Australia, under operational control. Company figures can differ for good reasons, such as a different boundary.
- It only checks emissions totals and changes. Claims about renewables, offsets or nature are found but not checked.

## Credits

Claim labels: Stammbach et al., *Environmental Claim Detection*, ACL 2023. Emissions data: Clean Energy Regulator.
