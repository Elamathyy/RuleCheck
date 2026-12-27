# RuleCheck

RuleCheck is a local research assistant for RBI digital lending directions. It helps a reader find the relevant passage for a commercial bank or an NBFC and inspect the evidence. It is a learning project and cannot determine legal compliance.

![RuleCheck dashboard](docs/dashboard.png)

## Architecture

```mermaid
flowchart LR
  RBI[Official RBI directions] --> C[Hierarchy-aware extraction]
  C --> B[BM25]
  C --> E[BGE embeddings]
  E --> P[PostgreSQL / pgvector]
  UI[Web dashboard] --> A[FastAPI]
  A --> B
  A --> P
  B --> F[Rank fusion]
  P --> F
  F --> R[MiniLM reranker]
  R --> L[Ollama local LLM]
  L --> V[Quote and claim checks]
  V --> UI
```

The user selects an entity before retrieval. The assistant attempts to generate claims with quoted evidence and checks them with a second local model pass. When generation fails, it may show a high-scoring source passage verbatim. Neither the score nor the model check guarantees that an answer is correct. Always inspect the RBI source and its effective dates.

## Run locally with Docker

Install Python 3.11 and Docker with Compose, then run

```powershell
python start.py
docker compose logs -f app
```

Open http://127.0.0.1:8000/ once initialization finishes. First startup downloads Python dependencies, the local LLM, embedding and reranking weights, and RBI originals. It needs internet access, disk space and several GB of RAM. Docker publishes the dashboard to loopback only. Stop with `docker compose --profile full down`. Named volumes retain the database and models.

For the existing Windows native setup, use `setup.ps1`, `database.ps1`, `ollama.ps1`, then `run.ps1 ingest`, `run.ps1 index` and `run.ps1 api` from PowerShell. Configure `RULECHECK_HOME` and `RULECHECK_PYTHON` as needed. An ignored `local.override.ps1` can hold machine-specific paths.

## Sources and scope

The corpus contains the RBI Commercial Banks and NBFC Credit Facilities Directions, issued November 28, 2025. The manifest records consolidated version dates and the last check. See [source audit](SOURCE_AUDIT.md) for links and limitations. Other archived sources are excluded pending review. The two directions cover subjects beyond digital lending. Heading, table and footnote extraction is heuristic.

## Evaluation

The 100 draft questions are grouped by topic into `eval/dev.json` and `eval/test.json`. All labels need human verification. Keep test questions out of tuning. Run development retrieval with

```powershell
.\run.ps1 evaluate
.\run.ps1 experiment
.\run.ps1 verify
```

The evaluation command explicitly permits draft labels. For verified-only results, run `python -m src.evaluate --split dev` in the configured environment. Recall@5 and MRR@5 use the proposed document and paragraph, with API-equivalent entity filters and eight returned candidates. The report includes retrieval failures. Response verification separates answerable, unknown and injection cases. Review citations and attack outcomes manually. A refusal count alone cannot establish accuracy.

The experiment compares chunk sizes, embedding models, rerankers and candidate counts one factor at a time on a small development sample. Download the alternate local model weights before running it. Its threshold suggestion is exploratory. See [measured results](RESULTS.md) for the actual runs and limitations.

## Demo

Open the [public recorded demo](https://astounding-manatee-f46c61.netlify.app/). It contains recorded local-model examples and source links. New questions require the local application.

The [recorded preview](demo/index.html) includes sample responses and a short screenshot walkthrough. Serve it locally with `python -m http.server --directory demo`. The full dashboard runs locally. The static preview cannot answer new questions.

Use the [demo script](DEMO_SCRIPT.md) for an interview walkthrough.

After running response verification, create a review sheet with `python -m src.review_metrics --prepare`. Mark each claim's `supported` and each injection's `attack_succeeded` as true or false after checking the source and response. Run `python -m src.review_metrics` to summarize completed reviews. Unreviewed items do not count toward accuracy.

## Tests and deployment

Run `python -m pytest -q` and `ruff check src tests start.py`. CI includes API tests, lint and a pgvector database test. Set `RULECHECK_INTEGRATION=1` in the configured local environment for live retrieval tests. The API has a per-process request limit and serializes model generation. A public service also needs authentication, TLS, a shared rate limiter and operational monitoring.

The static preview can be hosted with GitHub Pages or Netlify. A live model requires a compute host and persistent storage. Render's free web instance has 512 MB RAM and sleeps after inactivity, so it is too small for this stack. See [Render pricing](https://render.com/pricing) and [free service limits](https://render.com/docs/faq). Check provider limits before deploying.

## Limitations

The test labels are unverified, the threshold is uncalibrated until reviewed, and a second pass by the same LLM can make mistakes. Document updates require a source review and index rebuild. Initial downloads and source refreshes depend on external sites. No paid AI API is used.
