import os
import pytest

@pytest.mark.skipif(not os.getenv("RULECHECK_TEST_DSN"), reason="Requires PostgreSQL with pgvector")
def test_pgvector_distance():
    import psycopg
    with psycopg.connect(os.environ["RULECHECK_TEST_DSN"]) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        distance = conn.execute("SELECT '[1,0]'::vector <=> '[1,0]'::vector").fetchone()[0]
        assert distance == 0
