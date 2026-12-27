from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import perf_counter
import json
import logging
import re
import urllib.request
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from typing import Literal
from .search import Search
from .answer import answer
from .evaluate import RETRIEVAL_K
from . import config
from collections import defaultdict, deque
from time import monotonic

app = FastAPI(title="RuleCheck", version="1.0")
ROOT = Path(__file__).resolve().parent.parent
app.mount("/assets", StaticFiles(directory=ROOT / "web"), name="assets")
generation_lock = Lock()
log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(message)s")
rate_lock = Lock()
requests = defaultdict(deque)


def rate_limit(request):
    key = request.client.host if request.client else "local"
    now = monotonic()
    with rate_lock:
        q = requests[key]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= config.RATE_PER_MINUTE:
            raise HTTPException(429, "Rate limit reached. Try again in a minute.")
        q.append(now)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/library")
def library():
    return {"documents": json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))}


@app.get("/status")
def status():
    checks = {"corpus": False, "database": False, "model": False}
    try:
        checks["corpus"] = (ROOT / "data" / "chunks.json").is_file()
        with searcher().connect() as conn:
            row = conn.execute("SELECT value FROM rulecheck_index WHERE key='fingerprint'").fetchone()
            checks["database"] = bool(row and row[0] == searcher().fingerprint)
    except Exception:
        log.warning("Database readiness check failed", exc_info=True)
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(config.OLLAMA_URL + "/api/tags", timeout=2) as response:
            tags = json.load(response).get("models", [])
            checks["model"] = any(m.get("name") == config.LLM_MODEL for m in tags)
    except (OSError, ValueError):
        pass
    return {"ready": all(checks.values()), "checks": checks}


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    entity_type: Literal["commercial_bank", "nbfc"] | None = None


def guidance(message):
    return {"answer": message, "sources": [], "evidence": [], "warnings": []}


def prepare_question(body):
    """Handle conversational input before attempting local retrieval."""
    question = body.question.strip()
    if re.fullmatch(r"what are you doing[?!.\s]*", question, re.I):
        return guidance("I help you research RBI digital lending rules. Ask me about a specific requirement "
                        "and select Commercial bank or NBFC to search the relevant documents.")
    if re.fullmatch(r"(?:what (?:is|are) (?:the |this )?(?:use|purpose|concept|point) of (?:this |the )?(?:project|app|application|assistant|tool|rulecheck)|what (?:is|does) rulecheck(?: do)?|what does (?:this |the )(?:project|app|assistant|tool) do|how does (?:rulecheck|this (?:project|app|assistant|tool)) work)[?!.\s]*", question, re.I):
        return guidance("RuleCheck helps you research RBI digital lending rules. Select Commercial bank or NBFC, "
                        "then ask about a rule such as cooling-off periods, borrower data or grievance handling. "
                        "It searches the local RBI document collection and shows source passages and citations "
                        "for you to verify. It cannot determine legal compliance.")
    if re.fullmatch(r"(?:what can (?:you|i) (?:ask|do)(?: here| you)?|what questions can i ask|how (?:do i|to) use (?:this|rulecheck))[?!.\s]*", question, re.I):
        return guidance("Select Commercial bank or NBFC and ask a digital lending question. For example, "
                        "“What is the cooling-off period for digital loans?” or "
                        "“What consent is required to collect borrower data?”")
    if re.fullmatch(r"(?:hi|hey|hello|hiya|vanakkam)[!,.?\s]*", question, re.I):
        return guidance("Hello! I can help you research RBI digital lending rules. "
                        "Choose Commercial bank or NBFC, then ask about a topic such as the Key Facts Statement.")
    if not body.entity_type:
        return guidance("Please select Commercial bank or NBFC and ask your question again. "
                        "The applicable RBI directions differ by entity.")
    if re.fullmatch(r"(?:hey\s+)?(?:what\s+(?:is|are)\s+)?(?:the\s+)?key\s+facts(?:\s+statement)?[!,.?\s]*", question, re.I):
        return "What is a Key Facts Statement and what information must it include for digital loans?"
    return question


@lru_cache
def searcher():
    return Search()


@app.get("/health")
def health():
    return {"service": "rulecheck", "status": "running"}


@app.post("/ask")
def ask(body: Question, request: Request):
    rate_limit(request)
    return run_question(body)


def run_question(body):
    prepared = prepare_question(body)
    if isinstance(prepared, dict):
        return prepared
    if not generation_lock.acquire(blocking=False):
        raise HTTPException(429, "The local model is answering another question. Please try again shortly.")
    start = perf_counter()
    try:
        hits = searcher().query(prepared, k=RETRIEVAL_K, current_only=True, entity_type=body.entity_type)
        retrieved = perf_counter()
        result = answer(prepared, hits)
        end = perf_counter()
        result["elapsed_seconds"] = round(end - start, 2)
        log.info(json.dumps({"event": "question_complete", "entity": body.entity_type,
                             "retrieval_ms": round((retrieved-start)*1000),
                             "generation_ms": round((end-retrieved)*1000)}))
        return result
    except Exception as exc:
        log.exception("Local answer request failed")
        raise HTTPException(503, "Local corpus, database or model unavailable. Check setup.") from exc
    finally:
        generation_lock.release()


@app.post("/ask/stream")
def ask_stream(body: Question, request: Request):
    rate_limit(request)
    def events():
        def event(kind, data):
            return "data: " + json.dumps({"type": kind, "data": data}) + "\n\n"
        yield event("status", "Retrieving and verifying source evidence…")
        try:
            result = run_question(body)
            # Stream only verified text. Raw model tokens are never exposed.
            for word in result["answer"].split(" "):
                yield event("text", word + " ")
            yield event("result", result)
        except HTTPException as exc:
            yield event("error", exc.detail)
    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
