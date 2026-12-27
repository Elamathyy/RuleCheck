from fastapi.testclient import TestClient
from unittest.mock import patch
from src.api import app, requests

def test_api_asks_for_entity_when_missing():
    with TestClient(app) as client:
        response = client.post("/ask", json={"question": "What is cooling off?"})
        assert response.status_code == 200
        assert "Commercial bank or NBFC" in response.json()["answer"]


def test_greeting_does_not_need_local_services():
    with patch("src.api.searcher", side_effect=AssertionError("Unexpected retrieval")), TestClient(app) as client:
        response = client.post("/ask", json={"question": "hey"})
    assert response.status_code == 200
    assert "Hello!" in response.json()["answer"]


def test_project_help_does_not_search_rbi():
    with patch("src.api.searcher", side_effect=AssertionError("Unexpected retrieval")), TestClient(app) as client:
        for question in ("what are you doing", "what is the use of this project", "what can you do"):
            response = client.post("/ask", json={"question": question})
            assert response.status_code == 200
            assert "RBI" in response.json()["answer"] or "digital lending" in response.json()["answer"]

def test_stream_returns_verified_result():
    requests.clear()
    result = {"answer": "A supported answer.", "sources": [], "evidence": [], "warnings": []}
    with patch("src.api.run_question", return_value=result), TestClient(app) as client:
        response = client.post("/ask/stream", json={"question": "What is cooling off?", "entity_type": "nbfc"})
    assert response.status_code == 200
    assert '"type": "result"' in response.text
    assert '"type": "text"' in response.text

def test_dashboard_and_library():
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert len(client.get("/library").json()["documents"]) == 2
