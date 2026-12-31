# Code map: Greenwashing Claim Checker Using NLP and RAG

Every file, class, method and function in this project: what it does, and why it is there.

![Code map](code-map.png)


## Files

| File | What it is for | Uses |
|---|---|---|
| [config.py](../src/green/config.py) | Settings and folders. | nothing else here |
| [reports.py](../src/green/reports.py) | Turns PDF reports into sentences with page numbers. | [config.py](#configpy) |
| [regulator.py](../src/green/regulator.py) | The emissions that companies must report by law. | [config.py](#configpy) |
| [detector.py](../src/green/detector.py) | Decides whether a sentence is an environmental claim. | [config.py](#configpy) |
| [claims.py](../src/green/claims.py) | Turns a claim into something that can be calculated. | nothing else here |
| [verify.py](../src/green/verify.py) | Compares a claim with the regulator's data. | nothing else here |
| [retrieval.py](../src/green/retrieval.py) | Finds the passages that answer a question. | nothing else here |
| [answer.py](../src/green/answer.py) | Answers questions, always with page numbers. | [reports.py](#reportspy), [retrieval.py](#retrievalpy) |
| [server.py](../src/green/server.py) | A small web service that runs on your computer only. | [answer.py](#answerpy), [claims.py](#claimspy), [config.py](#configpy), [regulator.py](#regulatorpy), [reports.py](#reportspy), [retrieval.py](#retrievalpy), [verify.py](#verifypy) |
| [cli.py](../src/green/cli.py) | The commands you type. | [config.py](#configpy), [server.py](#serverpy), [evaluate.py](#evaluatepy) |
| [questions.py](../src/green/questions.py) | 24 questions with known answers, written by hand. | nothing else here |
| [evaluate.py](../src/green/evaluate.py) | Measures every part of the system. | [answer.py](#answerpy), [claims.py](#claimspy), [config.py](#configpy), [detector.py](#detectorpy), [questions.py](#questionspy), [regulator.py](#regulatorpy), [reports.py](#reportspy), [retrieval.py](#retrievalpy), [verify.py](#verifypy) |

## config.py

Settings and folders.

The data stays outside the repository, because the reports belong to the companies. One environment variable, `GREEN_DATA`, says where it is.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`companies()`](../src/green/config.py#L10) | Reads the list of companies and reports | Adding a company needs no change to the code | `App.__init__` in server.py, `main` in cli.py, `read_real_claims` in evaluate.py, `read_reports` in reports.py |

## reports.py

Turns PDF reports into sentences with page numbers.

A PDF does not contain sentences. It contains pieces of text with a position and a font. This file puts them together again and remembers the page of each sentence, because a quote without a page number is hard to check.

One detail mattered a lot. Small raised numbers are footnote marks. If they are kept, "FY24" with footnote 4 turns into "FY244", and the year is lost.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`class Sentence`](../src/green/reports.py#L15) | One sentence with its company, report, year and page | Every answer must point to a page | `passages`, `read_reports` |
| [`page_blocks()`](../src/green/reports.py#L23) | Reads the text of a page and drops footnote marks<br>*Takes* `page` | Otherwise "FY24" with note 4 reads as "FY244" | `read_reports` |
| [`split_sentences()`](../src/green/reports.py#L32) | Cuts text into sentences and bullet points<br>*Takes* `text` | Claims are checked one sentence at a time | `quote_answer` in answer.py, `read_reports` |
| [`read_reports()`](../src/green/reports.py#L37) | Reads all reports and saves the result<br>*Takes* `use_cache=True` | Reading PDFs is slow, so it is done once | `App.__init__` in server.py, `main` in evaluate.py |
| [`passages()`](../src/green/reports.py#L53) | Groups sentences into short passages, never across pages<br>*Takes* `sentences`, `size=90`, `overlap=1` | Search works better with a little context | `App.__init__` in server.py, `main` in evaluate.py |

## regulator.py

The emissions that companies must report by law.

One CSV file for each year, with one row for each company. The files are read into a table that can be asked for a name and a year. Names are compared in capital letters, because the spelling is not always the same.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`class Record`](../src/green/regulator.py#L10) | One company's emissions in one year | The evidence that claims are checked against | `Regulator.__init__` |
| [`.total()`](../src/green/regulator.py#L17) | Adds up the chosen scopes<br>*Takes* `scopes` | Claims usually cover scope 1 and 2 together | `made_up_claims` in evaluate.py, `check` in verify.py |
| [`_number()`](../src/green/regulator.py#L21) | Turns "32,911,665" into a number<br>*Takes* `text` | The files contain commas and other marks | `Regulator.__init__` |
| [`class Regulator`](../src/green/regulator.py#L26) | Holds every record, filed by company and year | Each claim needs a quick look at one or two exact years | `App.__init__` in server.py, `main` in evaluate.py |
| [`.__init__()`](../src/green/regulator.py#L27) | Reads one file per year and builds the lookup table<br>*Takes* `folder=None` | Column names are written with different capitals in different years, and this evens them out | runs when you create one |
| [`.get()`](../src/green/regulator.py#L39) | Finds the record of one company in one year<br>*Takes* `name`, `year` | Returns nothing if there is none, which makes the claim "unverifiable" | `check` in verify.py |
| [`.latest_year()`](../src/green/regulator.py#L42) | Finds the newest year for a company<br>*Takes* `name` | Shows progress towards future targets | `check` in verify.py |

## detector.py

Decides whether a sentence is an environmental claim.

Two kinds of clues are combined: words and pairs of words, and short pieces of three to five letters. The second kind helps with word forms it has never seen, such as *decarbonising* and *decarbonisation*.

The settings are chosen on one part of the data, and the score is measured on another part that is used only once.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`build()`](../src/green/detector.py#L18) | Creates the model with given settings<br>*Takes* `c` | Several settings are tried | `train_and_test` |
| [`load_split()`](../src/green/detector.py#L24) | Reads one part of the labelled data<br>*Takes* `name` | Training, validation or test | `train_and_test` |
| [`train_and_test()`](../src/green/detector.py#L29) | Chooses settings, then scores once on the test part | Produces the detector numbers in the README | `main` in evaluate.py |
| [`detect()`](../src/green/detector.py#L54) | Judges whether each new sentence is an environmental claim<br>*Takes* `texts` | Used on the real reports, where it flagged 473 of 5,181 sentences | `main` in evaluate.py |

## claims.py

Turns a claim into something that can be calculated.

This is the heart of the project. Sentences in reports are written to sound good and not to be calculated, so most of this file is about reading them carefully.

The order matters. First, everything that makes a comparison impossible is written down as a problem. Then the years are found, then the percentage, and at the end the direction: the closest word such as *fell* or *rose* decides whether the number is a plus or a minus.

When a sentence can be read as an aim or as a result, it is treated as an aim. The other way round, an honest company could be shown as wrong.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`class Claim`](../src/green/claims.py#L22) | What a claim says: how much, which scopes, from when to when | The checker needs these facts, not the wording | `parse` |
| [`full_year()`](../src/green/claims.py#L31) | Turns a short year such as "24" into 2024<br>*Takes* `text` | Reports write both FY24 and FY2024 | `parse` |
| [`scopes_in()`](../src/green/claims.py#L35) | Finds which emission scopes a sentence names<br>*Takes* `text` | "Scope 1, 2 and 3" must give all three | `parse` |
| [`parse()`](../src/green/claims.py#L43) | Reads a sentence and returns its claims, with reasons it might not be checkable<br>*Takes* `text`, `report_year`, `segments=()` | The hardest part: a target must not be mistaken for a result | `App.check` in server.py, `read_real_claims` in evaluate.py, `test_verifier` in evaluate.py |

## verify.py

Compares a claim with the regulator's data.

Each result carries three things: a label, a reason in words, and the calculation with both numbers. Someone who does not trust the label can redo the sum by hand.

The limits of 1.5 and 4 percentage points are written at the top of the file. They are my choice and not an official rule.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`class Verdict`](../src/green/verify.py#L12) | The result, the reason, the calculation and the sources | Anyone can check the working | `check` |
| [`.as_dict()`](../src/green/verify.py#L18) | Turns it into plain data | Needed for the JSON output | `read_real_claims` in evaluate.py, `App.check` in server.py |
| [`_grade()`](../src/green/verify.py#L22) | Turns a difference into supported, close or contradicted<br>*Takes* `gap`, `ok`, `close` | One place for the limits | `check` |
| [`check()`](../src/green/verify.py#L26) | Compares one claim with the regulator's figures and gives a verdict<br>*Takes* `claim`, `regulator`, `name` | The heart of the project. It says "unverifiable" when the data cannot answer | `App.check` in server.py, `make_server` in server.py, `read_real_claims` in evaluate.py, `test_verifier` in evaluate.py |

## retrieval.py

Finds the passages that answer a question.

Two ways of searching side by side. BM25 counts matching words and gives rare ones more weight. LSA squeezes the table of words into 128 numbers for each passage, so that passages with related words end up close together.

The words are cut in a special way: "FY19" becomes "fy" and "19", so that a question about "2019" or "FY 19" has a chance.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`simplify()`](../src/green/retrieval.py#L12) | Makes "per cent" and "%" the same<br>*Takes* `text` | Both are used in the reports | `Retriever.__init__`, `ungrounded` in answer.py |
| [`class Retriever`](../src/green/retrieval.py#L16) | A search index over all passages | Used for every question | `App.__init__` in server.py, `main` in evaluate.py |
| [`.__init__()`](../src/green/retrieval.py#L17) | Prepares the passages for keyword search and for search by meaning<br>*Takes* `passages`, `dims=128`, `k1=1.2`, `b=0.75` | The slow part, done once, so that every question is quick | runs when you create one |
| [`.search()`](../src/green/retrieval.py#L34) | Ranks the passages for a question<br>*Takes* `question`, `company=None`, `k=5`, `mode='keyword'` | Keyword search is the default, because it did best | `answer` in answer.py, `test_search` in evaluate.py |

## answer.py

Answers questions, always with page numbers.

Without a language model, the answer is simply the best sentences, copied. They cannot be wrong about what the report says.

With one, `ungrounded` decides whether its text may be shown. The rule is strict: at least one source, and no number that is missing in the sources it names.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`cite()`](../src/green/answer.py#L28) | Gives the company, report and page of a passage<br>*Takes* `p` | Every quote needs its source | `answer`, `quote_answer` |
| [`quote_answer()`](../src/green/answer.py#L32) | Picks the best sentences and quotes them exactly<br>*Takes* `retriever`, `question`, `hits`, `n=2` | Works without any language model | `answer`, `test_search` in evaluate.py |
| [`ungrounded()`](../src/green/answer.py#L49) | Lists what is wrong with a written answer<br>*Takes* `answer`, `passages` | Catches missing citations and invented numbers | `answer` |
| [`call_llm()`](../src/green/answer.py#L61) | Sends the question and the found passages to a language model, if you have set one up<br>*Takes* `prompt` | Optional. Without it, you still get exact quotes with page numbers | `answer` |
| [`answer()`](../src/green/answer.py#L74) | Searches, quotes, and checks any written answer<br>*Takes* `retriever`, `question`, `company=None`, `llm=None`, `k=5` | The function that everything else calls | `App.ask` in server.py, `ungrounded` |

## server.py

A small web service that runs on your computer only.

The server listens on `127.0.0.1` only, so no other computer can reach it. Questions are not written to a log, because they may show what somebody is looking into.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`class App`](../src/green/server.py#L21) | Holds the data and answers requests | Loaded once, then quick | `main` in cli.py |
| [`.__init__()`](../src/green/server.py#L22) | Loads the reports and the regulator data<br>*Takes* `retriever=None`, `regulator=None`, `known=None` | Tests can pass in their own small data | runs when you create one |
| [`.ask()`](../src/green/server.py#L27) | Checks the question, searches the reports and returns an answer with sources<br>*Takes* `body` | An empty question or an unknown company gets a clear error message | `make_server`, `main` in cli.py |
| [`.check()`](../src/green/server.py#L35) | Reads the claims in a sentence and compares each one with the regulator's data<br>*Takes* `body` | A missing year or an unknown company gets a clear error message | `make_server`, `main` in cli.py |
| [`make_server()`](../src/green/server.py#L45) | Creates the web server and connects it to the app<br>*Takes* `app`, `port=8000` | It listens only to this computer, so nobody else can reach it | `main` in cli.py |

## cli.py

The commands you type.

Each command does one thing. `check` does not load the reports at all, because it only needs the numbers of the regulator.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`main()`](../src/green/cli.py#L8) | Runs ask, check, serve or evaluate | One command for everything | you, from the command line |

## questions.py

24 questions with known answers, written by hand.

I wrote the questions by hand after reading the reports, so the right answers are known. This also makes them a little too easy, because many use the same words as the text. Somebody who has not read the reports would ask differently.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|

## evaluate.py

Measures every part of the system.

It produces every number in the README. The made-up claims use real companies and real figures. Half of them are true, and the other half are wrong by 6 to 25 percentage points, so the checker has to notice real differences and not only nonsense.

| Name | What it does | Why it is there | Used by |
|---|---|---|---|
| [`made_up_claims()`](../src/green/evaluate.py#L27) | Writes true and false claims from real figures<br>*Takes* `regulator`, `n=1000`, `seed=0` | Tests whether the arithmetic is right | `test_verifier` |
| [`test_verifier()`](../src/green/evaluate.py#L54) | Checks those claims and counts the results<br>*Takes* `regulator` | 1,000 claims, half of them false | `main` |
| [`test_search()`](../src/green/evaluate.py#L63) | Asks the 24 questions and sees if the right passage is found<br>*Takes* `retriever` | Compares three kinds of search | `main` |
| [`read_real_claims()`](../src/green/evaluate.py#L81) | Checks every claim in the real reports<br>*Takes* `sentences`, `regulator` | Produces the first table in the README | `main` |
| [`main()`](../src/green/evaluate.py#L98) | Runs everything and saves the results | Produces the numbers in the README | `main` in cli.py |

## Tests

Each test checks one promise that the code makes.

**[test_green.py](../tests/test_green.py)**

- Regulator reads commas and byte order mark
- Verdicts
- Targets are not mistaken for results
- Part of the business is not compared with the whole
- A cause is not mistaken for the subject
- Scopes
- Footnote marks do not join the year
- Search finds the right page
- Passages stay on one page
- Quotes are exact and cited
- Written answers must be grounded
- Server
