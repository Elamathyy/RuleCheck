"""Record public, non-personal questions from the running local API."""
import json
import urllib.request
from pathlib import Path
from .config import API_URL

def main():
    questions = [
        ("commercial_bank", "What is the cooling-off period for digital loans?"),
        ("nbfc", "What consent must an NBFC obtain before collecting borrower data?"),
        ("commercial_bank", "What is the weather in Chennai?")
    ]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    rows = []
    for entity, question in questions:
        req = urllib.request.Request(API_URL + "/ask", data=json.dumps(
            {"entity_type": entity, "question": question}).encode(),
            headers={"Content-Type": "application/json"})
        with opener.open(req, timeout=600) as response:
            result = json.load(response)
        rows.append({"entity": entity, "question": question, **result})
        print(entity, question, "=>", result["answer"], flush=True)
    Path("demo/cases.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")

if __name__ == "__main__":
    main()
