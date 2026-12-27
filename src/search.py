"""Local retrieval with reciprocal rank fusion and optional cross encoder."""
from pathlib import Path
import os
from hashlib import sha256
from .corpus import load_chunks
from . import config

EMBED = "BAAI/bge-small-en-v1.5"
RERANK = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def tokens(text):
    import re
    return re.findall(r"\w+", text.lower())


class Search:
    def __init__(self, chunks_path=Path("data/chunks.json"), candidates=None):
        from rank_bm25 import BM25Okapi
        self.chunks = load_chunks(chunks_path)
        self.chunks_path = chunks_path
        self.file_digest = sha256(chunks_path.read_bytes()).hexdigest()
        self.candidates = candidates or config.CANDIDATES
        self.fingerprint = sha256(chunks_path.read_bytes() + config.EMBED_MODEL.encode() +
                                  os.getenv("RULECHECK_EMBED_PATH", "").encode()).hexdigest()
        if not self.chunks:
            raise ValueError("Empty corpus")
        self.bm25 = BM25Okapi([tokens(c.retrieval_text) for c in self.chunks])
        self.encoder = None
        self.reranker = None

    def models(self):
        from sentence_transformers import SentenceTransformer, CrossEncoder
        if self.encoder is None:
            self.encoder = SentenceTransformer(os.getenv("RULECHECK_EMBED_PATH", config.EMBED_MODEL),
                                               device="cpu", local_files_only=True)
        if self.reranker is None:
            self.reranker = CrossEncoder(os.getenv("RULECHECK_RERANK_PATH", config.RERANK_MODEL),
                                         device="cpu", max_length=512, local_files_only=True)

    def connect(self):
        import psycopg
        from pgvector.psycopg import register_vector
        conn = psycopg.connect(os.environ["RULECHECK_DSN"], connect_timeout=5)
        register_vector(conn)
        return conn

    def index(self):
        from sentence_transformers import SentenceTransformer
        self.encoder = SentenceTransformer(os.getenv("RULECHECK_EMBED_PATH", config.EMBED_MODEL),
                                           device="cpu", local_files_only=True)
        vectors = self.encoder.encode([c.retrieval_text for c in self.chunks], normalize_embeddings=True,
                                      batch_size=16, show_progress_bar=True)
        with self.connect() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS chunks (id text PRIMARY KEY, embedding vector(384))")
            conn.execute("DELETE FROM chunks")
            with conn.cursor() as cur:
                cur.executemany("INSERT INTO chunks VALUES (%s,%s)", 
                                [(c.id, v) for c, v in zip(self.chunks, vectors)])
            conn.execute("CREATE TABLE IF NOT EXISTS rulecheck_index (key text PRIMARY KEY, value text NOT NULL)")
            conn.execute("INSERT INTO rulecheck_index VALUES ('fingerprint', %s) "
                         "ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value", (self.fingerprint,))

    def query(self, question, mode="rerank", k=5, current_only=False, entity_type=None):
        if hasattr(self, "chunks_path") and sha256(self.chunks_path.read_bytes()).hexdigest() != self.file_digest:
            raise RuntimeError("Corpus changed. Rebuild the index and restart the API.")
        if mode not in {"bm25", "vector", "hybrid", "rerank"}:
            raise ValueError("Unknown retrieval mode")
        if not question.strip():
            return []
        n = min(self.candidates, len(self.chunks))
        eligible = {i for i, c in enumerate(self.chunks)
                    if (not current_only or c.status == "active")
                    and (entity_type is None or c.entity_type == entity_type)}
        lexical = []
        if mode != "vector":
            scores = self.bm25.get_scores(tokens(question))
            lexical = sorted(eligible, key=lambda i: scores[i], reverse=True)[:n]
            lexical = [i for i in lexical if scores[i] > 0]
        if mode == "bm25":
            return [(self.chunks[i], float(scores[i])) for i in lexical[:k]]
        if self.encoder is None:
            from sentence_transformers import SentenceTransformer
            self.encoder = SentenceTransformer(os.getenv("RULECHECK_EMBED_PATH", config.EMBED_MODEL),
                                               device="cpu", local_files_only=True)
        vector = self.encoder.encode("Represent this sentence for searching relevant passages: " + question,
                                     normalize_embeddings=True)
        with self.connect() as conn:
            fingerprint = conn.execute("SELECT value FROM rulecheck_index WHERE key='fingerprint'").fetchone()
            if not fingerprint or fingerprint[0] != self.fingerprint:
                raise RuntimeError("Stale vector index. Rebuild the index and restart the API.")
            rows = conn.execute("SELECT id FROM chunks ORDER BY embedding <=> %s LIMIT %s",
                                (vector, len(self.chunks) if current_only or entity_type else n)).fetchall()
        lookup = {c.id: i for i, c in enumerate(self.chunks)}
        semantic = [lookup[r[0]] for r in rows if r[0] in lookup and lookup[r[0]] in eligible][:n]
        if mode == "vector":
            return [(self.chunks[i], 1 / (rank + 1)) for rank, i in enumerate(semantic[:k])]
        fused = {}
        for ranking in (lexical, semantic):
            for rank, i in enumerate(ranking):
                fused[i] = fused.get(i, 0) + 1 / (60 + rank + 1)
        order = sorted(fused, key=fused.get, reverse=True)[:n]
        if mode == "rerank" and order:
            self.models()
            values = self.reranker.predict([(question, self.chunks[i].retrieval_text) for i in order])
            fused = dict(zip(order, map(float, values)))
            order = sorted(order, key=fused.get, reverse=True)
        return [(self.chunks[i], float(fused[i])) for i in order[:k]]


if __name__ == "__main__":
    Search().index()
