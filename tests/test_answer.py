from dataclasses import replace
from unittest.mock import patch
import json
from src.answer import answer, NOT_FOUND
from src.corpus import Chunk

def chunk():
    return Chunk("a", "Fixture", "2025-01-01", "https://www.rbi.org.in/test",
                 "active", "10", "Section", "A borrower may exit the loan. The lender records the request.")

def test_replaced_and_weak_evidence_refused():
    c = chunk()
    assert answer("question", [(replace(c, status="replaced"), 4), (c, -1)])["answer"] == NOT_FOUND

def test_claims_require_exact_quotes_and_entailment():
    claims = {"claims": [{"text": "The borrower may exit.", "quote": "A borrower may exit the loan.", "source_id": 1}]}
    with patch("src.answer.chat", side_effect=[iter([json.dumps(claims)]), iter(['{"supported":[true]}'])]):
        result = answer("Can they exit?", [(chunk(), 3)])
    assert result["answer"] == "The borrower may exit."
    assert result["evidence"][0]["quote"] == claims["claims"][0]["quote"]
    with patch("src.answer.chat", side_effect=[iter([json.dumps(claims)]), iter(['{"supported":[false]}'])]):
        assert answer("Can they exit?", [(chunk(), 2)])["answer"] == NOT_FOUND

def test_fabricated_quote_refused():
    claims = {"claims": [{"text": "Invented.", "quote": "A made-up quotation.", "source_id": 1}]}
    with patch("src.answer.chat", return_value=iter([json.dumps(claims)])):
        assert answer("question", [(chunk(), 2)])["answer"] == NOT_FOUND
