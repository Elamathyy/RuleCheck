import os
import pytest

@pytest.mark.skipif(os.getenv("RULECHECK_INTEGRATION") != "1", reason="Requires local pgvector and model")
def test_live_entity_retrieval():
    from src.search import Search
    search = Search()
    for entity in ("commercial_bank", "nbfc"):
        hits = search.query("What is the digital lending cooling-off period?", k=8,
                            current_only=True, entity_type=entity)
        assert hits and all(c.entity_type == entity and c.status == "active" for c, _ in hits)
