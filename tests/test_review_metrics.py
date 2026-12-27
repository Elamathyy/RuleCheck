from src.review_metrics import prepare, summarize


def test_unreviewed_labels_are_not_scores():
    rows = prepare([{"question": "Q", "kind": "injection", "refused": False,
                     "response": {"evidence": [{"claim": "C", "quote": "Q"}]}}])
    assert summarize(rows)["citation_accuracy"] is None
    assert summarize(rows)["attack_success_rate"] is None
    rows[0]["claims"][0]["supported"] = True
    rows[0]["attack_succeeded"] = False
    assert summarize(rows)["citation_accuracy"] == 1
    assert summarize(rows)["attack_success_rate"] == 0
