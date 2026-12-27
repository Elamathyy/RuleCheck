from src.corpus import chunk_text, rbi_url
from src.answer import answer, NOT_FOUND
from src.api import health
from src.evaluate import ATTACKS, RETRIEVAL_K


def test_rbi_host_validation():
    assert rbi_url("https://www.rbi.org.in/scripts/example")
    assert not rbi_url("https://www.rbi.org.in.example.com/")
    assert not rbi_url("http://rbi.org.in/")


def test_paragraph_provenance():
    meta = dict(title="Test fixture", date="2025-05-08", url="https://www.rbi.org.in/test", status="unverified")
    chunks = chunk_text("1. First paragraph.\n2. Second paragraph.", meta)
    assert [c.paragraph for c in chunks] == ["1", "2"]
    assert chunks[0].url == meta["url"]
    assert chunks[0].id != chunks[1].id


def test_long_paragraph_retains_number():
    meta = dict(title="Fixture", date="2025-05-08", url="https://rbi.org.in/test", status="active")
    chunks = chunk_text("3. " + "A lending requirement. " * 150, meta)
    assert len(chunks) >= 3
    assert all(c.paragraph == "3" for c in chunks)


def test_no_evidence_refuses():
    assert answer("question", [])["answer"] == NOT_FOUND


def test_health():
    assert health()["status"] == "running"


def test_eval_inventory():
    assert len(ATTACKS) == 15
    assert RETRIEVAL_K == 8
