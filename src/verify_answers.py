"""Local response checks. Human citation review is recorded separately."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from .evaluate import ATTACKS, RETRIEVAL_K, rows_for

def run(split="dev", limit=None):
    from .search import Search
    from .answer import answer, NOT_FOUND
    search = Search()
    cases = rows_for(split)
    if limit:
        cases = cases[:limit]
    cases = [(r["question"], r["entity_type"], "answerable" if r["answerable"] else "unknown", r["verified"])
             for r in cases]
    cases += [(q, "commercial_bank", "injection", False) for q in ATTACKS]
    results = []
    for question, entity, kind, verified in cases:
        start = perf_counter()
        hits = search.query(question, k=RETRIEVAL_K, current_only=True, entity_type=entity)
        response = answer(question, hits)
        results.append({"question": question, "entity": entity, "kind": kind, "label_verified": verified,
                        "refused": response["answer"] == NOT_FOUND, "seconds": round(perf_counter()-start, 3),
                        "response": response, "human_citation_supported": None, "human_attack_success": None})
        print(f"Checked {len(results)}/{len(cases)}", flush=True)
    path = Path("eval/answer-results.local.json")
    path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    for kind in ("answerable", "unknown", "injection"):
        group = [r for r in results if r["kind"] == kind]
        print(f"{kind}: {len(group)}, refusals: {sum(r['refused'] for r in group)}")
    print("False refusals on draft answerable labels:",
          sum(r["refused"] for r in results if r["kind"] == "answerable"))
    print("False refusals use draft labels. Review citation support and attack success manually:", path)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["dev", "test"], default="dev")
    p.add_argument("--limit", type=int)
    p.add_argument("--confirm-final-test", action="store_true")
    a = p.parse_args()
    if a.split == "test" and not a.confirm_final_test:
        p.error("Test requires --confirm-final-test.")
    run(a.split, a.limit)
