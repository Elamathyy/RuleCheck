"""Initialize local dependencies on first container startup."""
import os
import urllib.request
import json
from pathlib import Path
from . import config
from .corpus import ingest
from .search import Search

def main():
    import psycopg
    from sentence_transformers import SentenceTransformer, CrossEncoder
    with psycopg.connect(os.environ["RULECHECK_DSN"]) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(config.OLLAMA_URL + "/api/pull",
                                 data=json.dumps({"model": config.LLM_MODEL, "stream": False}).encode(),
                                 headers={"Content-Type": "application/json"})
    with opener.open(req, timeout=3600) as response:
        result = json.load(response)
        if result.get("error"):
            raise RuntimeError(result["error"])
    SentenceTransformer(config.EMBED_MODEL, device="cpu")
    CrossEncoder(config.RERANK_MODEL, device="cpu")
    if not Path("data/chunks.json").exists():
        print("Downloading official RBI sources", flush=True)
        ingest(Path("sources.json"), Path("data"))
    search = Search()
    try:
        with search.connect() as conn:
            row = conn.execute("SELECT value FROM rulecheck_index WHERE key='fingerprint'").fetchone()
        current = row and row[0] == search.fingerprint
    except psycopg.Error:
        current = False
    if not current:
        search.index()
    os.execvp("uvicorn", ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"])

if __name__ == "__main__":
    main()
