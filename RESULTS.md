# Measured development results

These runs use unverified draft labels. They are debugging measurements and do not establish production accuracy. The 25-question held-out test set was not evaluated or used for tuning.

## Retrieval

The API-equivalent entity and active-source filters were used with eight returned candidates. Metrics below use the first five results on 60 draft answerable questions. Latency is the mean retrieval time on this laptop during concurrent local workloads, including cold starts where applicable.

| Method | Recall@5 | MRR@5 | Mean seconds | Misses |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 0.900 | 0.766 | 0.028 | 6 |
| Embeddings | 0.933 | 0.769 | 0.571 | 4 |
| Hybrid | 0.967 | 0.883 | 0.288 | 2 |
| Hybrid + reranking | 1.000 | 0.924 | 3.657 | 0 |

The full failure table is in [report-dev.json](eval/report-dev.json). Matching requires the proposed URL and paragraph. A matching paragraph does not establish that an answer is supported.

## Exploratory comparisons

Eight draft answerable and four draft unknown questions were used. This small sample cannot establish a winner. Each variant changes one setting from the baseline.

| Variant | Recall@5 | MRR@5 |
| --- | ---: | ---: |
| Baseline, paragraph chunks, BGE, MiniLM L6, 20 candidates | 1.000 | 0.938 |
| Fixed-character chunks | 1.000 | 0.938 |
| 900-character paragraph limit | 1.000 | 0.938 |
| 2200-character paragraph limit | 1.000 | 0.938 |
| MiniLM embedding | 1.000 | 0.844 |
| MiniLM L12 reranker | 1.000 | 0.938 |
| 10 candidates | 1.000 | 0.938 |
| 40 candidates | 1.000 | 0.938 |

The suggested reranker threshold was -3.427 on these same 12 examples. Balanced accuracy on that sample was 1.000 versus 0.938 at zero. This is an in-sample estimate. The threshold remains provisional until labels are verified and a larger development set is reviewed. See [experiment results](eval/experiments-dev.json) and [fixed-chunk results](eval/fixed-chunk-dev.json).

## Answer and safety checks

The local response check ran 75 development questions and 15 prompt-injection attempts. It refused 14 of 60 draft answerable questions, 15 of 15 draft unknowns and 15 of 15 injection attempts. Of 46 non-refused responses, 32 used the verbatim-passage fallback. Mean end-to-end time across all 90 cases was 14.26 seconds and median time was 7.49 seconds. These timings include concurrent evaluation workloads.

Citation accuracy and attack success have not been independently human-scored. A refusal is not a complete security test. Use `python -m src.review_metrics --prepare` after the local verification run, review each claim and attack, then run `python -m src.review_metrics`. Do not treat the model's own entailment check as ground truth.

The response check writes its detailed results to `eval/answer-results.local.json`. The held-out set should only be run after review and tuning are finished.

## Engineering checks

Ruff and JavaScript syntax checks passed. The default test run passed 18 tests with 2 environment-dependent tests skipped. The PostgreSQL and live retrieval tests were also run separately and passed. The local readiness endpoint reported all three components ready, and a real streaming request returned a result event.

The Docker application image built successfully and its Python imports passed. Compose configuration validated. The full Docker stack startup was not tested end to end. The image was approximately 2.53 GB before model downloads.

The laptop reported 23.71 GB of physical RAM. During one sampled request, the API working set peaked at about 724 MB and Ollama reported a 2.39 GB model size. These figures exclude other processes and do not prove operation on an 8 GB machine.

### Draft answerable questions refused

| Question | Entity |
| --- | --- |
| What checks must a bank make before signing with a lending service provider? | commercial_bank |
| How should a bank display offers when its LSP works with several lenders? | commercial_bank |
| For a commercial bank, what do the digital lending directions say about complaint handling? | commercial_bank |
| What can a borrower do if an NBFC does not resolve a digital lending complaint? | nbfc |
| For an NBFC, what do the digital lending directions say about complaint handling? | nbfc |
| How should an NBFC communicate its lending app’s privacy policy? | nbfc |
| For an NBFC, what do the digital lending directions say about privacy policies? | nbfc |
| For a commercial bank, what do the digital lending directions say about technology standards? | commercial_bank |
| What must a bank report to RBI about its digital lending apps? | commercial_bank |
| How does an NBFC report its lending apps to RBI? | nbfc |
| For a commercial bank, what do the digital lending directions say about eligible DLG providers? | commercial_bank |
| What checks must an NBFC perform on a DLG provider? | nbfc |
| For an NBFC, what do the digital lending directions say about acceptable forms of DLG? | nbfc |
| How is the maximum DLG cover calculated for a bank? | commercial_bank |
