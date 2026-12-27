# Extraction and chunking

The parser tracks chapter, section, paragraph and clause labels. RBI's single-cell layout tables are unwrapped and multi-cell rows are kept as text with separators. Superscripts are represented as `[sup:...]`, including amendment markers. Some amendment notes are classified as footnotes. Table structure and footnote association remain heuristic and need manual checks against the HTML.

Long blocks split at sentence or word boundaries. Short trailing sentences can overlap when they fit. A single unbroken token is retained rather than cut mid-word. BM25, embeddings and reranking receive the title and hierarchy alongside the passage.

To rebuild from the saved originals and inspect samples, run from the project folder in the configured Python environment.

```powershell
. .\local.ps1
python -m src.rebuild_local
python -m src.spot_check --count 20
.\run.ps1 index
```

Rebuilding changes chunk IDs. Earlier evaluation labels and metrics are no longer valid for this index. The spot-check compares normalized passage text against re-extracted local originals. It does not establish that every heading or legal interpretation is correct.
