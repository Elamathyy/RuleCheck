"""Runtime configuration. Defaults keep services on the local machine."""
import os

OLLAMA_URL = os.getenv("RULECHECK_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
LLM_MODEL = os.getenv("RULECHECK_LLM_MODEL", "llama3.2:3b")
EMBED_MODEL = os.getenv("RULECHECK_EMBED_MODEL", "BAAI/bge-small-en-v1.5")
RERANK_MODEL = os.getenv("RULECHECK_RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
API_URL = os.getenv("RULECHECK_API_URL", "http://127.0.0.1:8000").rstrip("/")
CANDIDATES = int(os.getenv("RULECHECK_CANDIDATES", "20"))
THRESHOLD = float(os.getenv("RULECHECK_THRESHOLD", "-3.426718235015869"))
RATE_PER_MINUTE = int(os.getenv("RULECHECK_RATE_PER_MINUTE", "30"))
