from dataclasses import replace
from src.corpus import Chunk
from src.search import Search
from src.api import Question
import pytest
from pydantic import ValidationError


def test_entity_filter_excludes_other_and_inactive():
    bank = Chunk("1", "Bank", "2025", "https://rbi.org.in/a", "active",
                 "1", "", "loan", entity_type="commercial_bank")
    nbfc = replace(bank, id="2", entity_type="nbfc")
    old = replace(bank, id="3", status="replaced")
    search = Search.__new__(Search)
    search.candidates = 20
    search.chunks = [bank, nbfc, old]
    class Scores:
        def get_scores(self, tokens):
            return [1, 1, 1]
    search.bm25 = Scores()
    hits = search.query("loan", mode="bm25", current_only=True, entity_type="commercial_bank")
    assert [c.id for c, _ in hits] == ["1"]
    hits = search.query("loan", mode="bm25", current_only=True, entity_type="nbfc")
    assert [c.id for c, _ in hits] == ["2"]


def test_api_rejects_invalid_entity():
    with pytest.raises(ValidationError):
        Question(question="What is a loan?", entity_type="unknown")
