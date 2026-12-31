# Greenwashing Claim Checker Using NLP and RAG

Companies publish climate claims. Australian companies above a size limit must also report their emissions to the government. This project puts the two side by side.

It does three things:

1. **Finds claims** in sustainability and annual reports.
2. **Checks them** against Clean Energy Regulator data and shows the calculation.
3. **Answers questions** about the reports, with the page number for every quote.

It never says a company is greenwashing. It says what one claim states, what one source shows, and leaves the judgement to a person.

![How a claim is checked and a question is answered](images/how-it-works.png)

*The numbers are a real example from the results below.*

## Why this matters

**Greenwashing** means making something look better for the environment than it is. It is common. In 2022 the Australian consumer authority looked at the websites of 247 businesses and [found claims of concern at 57% of them](https://www.accc.gov.au/media-release/accc-greenwashing-internet-sweep-unearths-widespread-concerning-claims). It has also become expensive. In 2024 a court ordered the pension fund [Mercer](https://asic.gov.au/about-asic/news-centre/find-a-media-release/2024-releases/24-173mr-asic-s-first-greenwashing-case-results-in-landmark-11-3-million-penalty-for-mercer/) to pay 11.3 million dollars and the investment company [Vanguard](https://asic.gov.au/about-asic/news-centre/find-a-media-release/2024-releases/24-213mr-asic-s-vanguard-greenwashing-action-results-in-record-12-9-million-penalty) to pay 12.9 million, for misleading green claims.

Checking claims by hand is slow. A single annual report can have 200 pages, and the important number may be in a footnote. At the same time, there is a good source to compare with. In Australia, company groups that cause 50,000 tonnes of greenhouse gases or more in a year have to report them to the [Clean Energy Regulator](https://cer.gov.au/schemes/national-greenhouse-and-energy-reporting-scheme/assess-your-obligations), which publishes the totals. So for some claims, a computer can do the comparison.

This program takes over the part that is boring and exact: finding the sentence, looking up two numbers and doing the sum. The part that needs judgement stays with a person.

### What is counted as an emission?

![The three scopes](images/scopes.png)

Emissions are sorted into three **scopes**. This matters a lot when claims are compared. A gas company can cut its scope 1 and 2 to almost nothing while its customers burn more gas than ever, because that belongs to scope 3. The regulator only collects scopes 1 and 2.

### The words used on this page

| Term | Meaning |
|---|---|
| FY24 | the financial year that ends in June 2024 |
| kt | kilotonne, 1,000 tonnes |
| Base year | the year that a change is compared with |
| Boundary | which parts of a company are counted. A company may own 20% of a power station that somebody else runs |
| Passage | a few sentences of a report, with their page number |
| Unverifiable | the claim may be true, but this data cannot show it |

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

## Following one claim from start to finish

> Scope 1 and 2 emissions fell 23.3% compared to FY19.

**1. Read it.** [claims.py](src/green/claims.py) turns the sentence into something that can be calculated:

| Field | Value | Where it comes from |
|---|---|---|
| kind | change | a percentage, and no deadline |
| value | −0.233 | "23.3%", and the nearest direction word is "fell" |
| scopes | 1 and 2 | "Scope 1 and 2" |
| base | 2019 | "compared to FY19" |
| year | 2024 | nothing is said, so it is the year of the report |
| problems | none | |

**2. Look up two numbers.** The regulator has 43,247,971 tonnes for FY19 and 33,176,089 tonnes for FY24.

**3. Calculate.** 33,176,089 / 43,247,971 − 1 = **−23.3%**.

**4. Compare.** The difference is almost zero, so the claim is *supported*. Up to 1.5 percentage points would still count as supported, because companies round their figures. Up to 4 points is called *close*, and more than that is *contradicted*.

Other sentences stop at step 1, and the program says why:

| Sentence | What it says |
|---|---|
| Our Scope 3 emissions fell by 10% since FY20. | includes scope 3, which the regulator does not collect |
| Emissions intensity fell by 5% since FY19. | is about intensity and not total emissions, and names no scope |
| We aim to reduce Scope 1 and 2 emissions by at least 52% by FY35 compared with FY19. | is a target, so the deadline decides whether it can be judged yet |

**Intensity** is a favourite in glossy reports. It means emissions *per unit*, for example per tonne of steel. If a company produces twice as much with 5% less per tonne, its intensity falls and its total emissions nearly double.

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

**What the detector's score means.** Of 265 test sentences, 67 are environmental claims. The detector finds 82% of them, and when it says "claim", it is right 73% of the time. Together that gives an F1 of 0.78. Calling every sentence a claim would give 0.40.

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

**[Read the full guide](docs/CODE_MAP.md)** to see why each of these 45 functions, classes and methods is there, and what uses it. Every name in the guide links to its code.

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

## Questions you might ask

**Why is no language model used for the checking?** Because the result has to be exact, and everybody must be able to follow it. A model that is right most of the time is not good enough when a company is accused of something. The calculation is simple arithmetic, so it is done with simple arithmetic.

**What if a language model writes the answers?** Then the program does not trust it. Suppose the passage says "a 52% reduction by FY35", and the model writes "AGL aims for a 60% cut [1]". The number 60 is not in passage 1, so the answer is thrown away. An answer without any source is thrown away as well.

**Does "supported" mean that the company is green?** No. It means that one sentence agrees with one source. A company can report its figures perfectly and still be a large polluter. It can also be right about everything it says and silent about the rest.

**Why are so many claims unverifiable?** 25 of 34 claims could not be checked, and that is a result in itself. Many sentences leave out the starting year, or speak about only one part of the business. A reader of the report cannot check them either.

**What would come next?** More companies and more years, and people who judge the results without seeing the program's answer. Only then would it be clear how often it is wrong on reports it was not built with.

## Limits

- Two companies and one year of reports.
- Regulator data covers scope 1 and 2 in Australia, under operational control. Company figures can differ for good reasons, such as a different boundary.
- It only checks emissions totals and changes. Claims about renewables, offsets or nature are found but not checked.

## Credits

Claim labels: Stammbach et al., *Environmental Claim Detection*, ACL 2023. Emissions data: Clean Energy Regulator.
