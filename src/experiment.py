"""One-factor-at-a-time local retrieval experiments on a small dev sample."""
import json
import time
from pathlib import Path
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder
from .corpus import chunk_text, load_chunks
from .rebuild_local import original
from .search import tokens
from .evaluate import rows_for
from . import config
import os
from dataclasses import replace
from hashlib import sha256
import argparse

def run(fixed_only=False):
    rows = rows_for("dev")
    positives = [r for r in rows if r["answerable"]]
    negatives = [r for r in rows if not r["answerable"]]
    sample = [positives[i] for i in np.linspace(0, len(positives)-1, 8, dtype=int)] + negatives[:4]
    docs = json.loads(Path("sources.json").read_text(encoding="utf-8"))
    originals = [(d, original(d)[0]) for d in docs]
    base = load_chunks(Path("data/chunks.json"))
    embed_name = os.getenv("RULECHECK_EMBED_PATH", config.EMBED_MODEL)
    rerank_name = os.getenv("RULECHECK_RERANK_PATH", config.RERANK_MODEL)
    variants = [
        ("baseline", 1400, embed_name, rerank_name, 20),
        ("chunk_900", 900, embed_name, rerank_name, 20),
        ("chunk_2200", 2200, embed_name, rerank_name, 20),
        ("embedding_minilm", 1400, "sentence-transformers/all-MiniLM-L6-v2", rerank_name, 20),
        ("reranker_l12", 1400, embed_name, "cross-encoder/ms-marco-MiniLM-L-12-v2", 20),
        ("candidates_10", 1400, embed_name, rerank_name, 10),
        ("candidates_40", 1400, embed_name, rerank_name, 40)]
    if fixed_only:
        variants = [("fixed_characters", 1400, embed_name, rerank_name, 20)]
    encoders, rerankers, vectors, report, scores = {}, {}, {}, {}, []
    for name, size, embedding, reranker, candidates in variants:
        start = time.perf_counter()
        chunks = base if size == 1400 else [c for d, t in originals for c in chunk_text(t, d, limit=size)]
        if name == "fixed_characters":
            chunks = [replace(c, id=sha256(f"{c.id}:{i}".encode()).hexdigest(), text=c.text[i:i+size])
                      for d, t in originals for c in chunk_text(t, d, limit=100000)
                      for i in range(0, len(c.text), size)]
        key = (size, embedding)
        if embedding not in encoders:
            encoders[embedding] = SentenceTransformer(embedding, device="cpu", local_files_only=True)
        if reranker not in rerankers:
            rerankers[reranker] = CrossEncoder(reranker, device="cpu", local_files_only=True, max_length=512)
        if key not in vectors:
            vectors[key] = encoders[embedding].encode([c.retrieval_text for c in chunks],
                                                       normalize_embeddings=True, batch_size=16)
        matrix = vectors[key]
        bm = BM25Okapi([tokens(c.retrieval_text) for c in chunks])
        ranks = []
        for row in sample:
            ids = [i for i,c in enumerate(chunks) if c.status == "active" and c.entity_type == row["entity_type"]]
            query = row["question"]
            lexical_scores = bm.get_scores(tokens(query))
            lex = sorted(ids, key=lambda i: lexical_scores[i], reverse=True)[:candidates]
            vec = encoders[embedding].encode("Represent this sentence for searching relevant passages: " + query,
                                             normalize_embeddings=True)
            sim = matrix @ vec
            semantic = sorted(ids, key=lambda i: sim[i], reverse=True)[:candidates]
            fusion = {}
            for ranking in (lex, semantic):
                for rank, i in enumerate(ranking, 1):
                    fusion[i] = fusion.get(i, 0) + 1/(60+rank)
            order = sorted(fusion, key=fusion.get, reverse=True)[:candidates]
            values = rerankers[reranker].predict([(query, chunks[i].retrieval_text) for i in order])
            ranked = [i for i, _ in sorted(zip(order, values), key=lambda x: x[1], reverse=True)]
            if name == "baseline":
                scores.append((float(max(values)) if len(values) else -100.0, row["answerable"]))
            if row["answerable"]:
                ranks.append(next((j for j,i in enumerate(ranked[:5], 1)
                                   if chunks[i].url == row["url"] and chunks[i].paragraph == row["paragraph"]), None))
        report[name] = {"answerable": len(ranks), "recall_at_5": sum(r is not None for r in ranks)/len(ranks),
                        "mrr_at_5": sum(1/r for r in ranks if r)/len(ranks),
                        "elapsed_seconds_including_setup": round(time.perf_counter()-start, 2)}
        print(name, report[name], flush=True)
    if fixed_only:
        Path("eval/fixed-chunk.local.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return
    thresholds = sorted(set(s for s, _ in scores))
    def balanced(t):
        pos = [s for s, y in scores if y]
        neg = [s for s, y in scores if not y]
        return (sum(s >= t for s in pos)/len(pos) + sum(s < t for s in neg)/len(neg))/2
    best = max(thresholds, key=balanced)
    result = {"warning": "Small unverified dev sample; exploratory only. No test data used.",
              "sample_answerable": 8, "sample_unknown": 4, "variants": report,
              "threshold_suggestion": {"value": best, "balanced_accuracy": balanced(best),
                                       "default": 0, "default_balanced_accuracy": balanced(0)}}
    Path("eval/experiments.local.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Threshold exploration:", result["threshold_suggestion"])

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixed-only", action="store_true")
    run(parser.parse_args().fixed_only)
