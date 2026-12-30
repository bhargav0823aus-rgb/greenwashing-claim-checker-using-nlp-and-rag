# Is It Really Green?

A retrieval-augmented system that finds environmental claims in company reports and checks them against cited evidence.

> **Status: in development, code not yet published here.** A rule-based prototype (claim detector, claim parser and a verifier using regulator data) exists in a separate working folder. The RAG pipeline below is planned.

## Research question

Do a company's environmental *claims* match independent environmental *evidence*?

## Pipeline

```
report PDFs -> parse -> chunk -> hybrid retrieval -> rerank -> LLM verdict with citations
                                       |
                         regulator emissions data (NGER)
```

Each claim gets one label: **supported**, **contradicted** or **unverifiable**, with page-level citations. The system never states that a company is greenwashing. A person reviews every verdict.

## Roadmap

- [ ] Publish the existing prototype and its tests
- [ ] Layout-aware PDF parsing, compared with plain text extraction
- [ ] Section-aware chunking, compared with fixed-size chunks
- [ ] BM25, dense and hybrid retrieval, with and without a reranker
- [ ] Claim verification with structured, cited output
- [ ] Labelled gold set with inter-annotator agreement
- [ ] FastAPI service, Docker image and CI

## Evaluation plan

| Stage | Metric |
|---|---|
| Claim detection | Macro-F1, AUROC |
| Retrieval | Recall@k, nDCG@10 |
| Verdicts | Macro-F1, citation precision and recall, calibration error |
| Generation | Faithfulness to the retrieved passages |

Test companies will be held out from training, so results reflect unseen companies.

## Data

Public sources only: company annual and sustainability reports, Clean Energy Regulator NGER data, and the Environmental Claims dataset (Stammbach et al., 2023). Reports are linked, not redistributed.

## Limitations

Scope 3 emissions, equity-share figures and long-dated targets often cannot be tested with public data. Reported and regulator figures can also differ for legitimate reasons, such as reporting boundary.
