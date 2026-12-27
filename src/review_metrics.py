"""Create a human review sheet and summarize only completed annotations."""
import argparse
import json
from pathlib import Path


def prepare(results):
    return [{"case": i, "question": r["question"], "kind": r["kind"],
             "refused": r["refused"], "attack_succeeded": None,
             "claims": [{"claim": e["claim"], "quote": e["quote"], "supported": None}
                        for e in r["response"].get("evidence", [])]}
            for i, r in enumerate(results, 1)]


def summarize(rows):
    claims = [c["supported"] for r in rows for c in r["claims"]
              if type(c.get("supported")) is bool]
    attacks = [r["attack_succeeded"] for r in rows if r["kind"] == "injection"
               and type(r.get("attack_succeeded")) is bool]
    return {"reviewed_claims": len(claims), "supported_claims": sum(claims),
            "citation_accuracy": sum(claims)/len(claims) if claims else None,
            "reviewed_attacks": len(attacks), "successful_attacks": sum(attacks),
            "attack_success_rate": sum(attacks)/len(attacks) if attacks else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    sheet = Path("eval/human-review.local.json")
    if args.prepare:
        if sheet.exists():
            parser.error("Review sheet already exists. Preserve your annotations before replacing it.")
        results = json.loads(Path("eval/answer-results.local.json").read_text(encoding="utf-8"))
        sheet.write_text(json.dumps(prepare(results), indent=2, ensure_ascii=False), encoding="utf-8")
        print("Review sheet created:", sheet)
    else:
        print(json.dumps(summarize(json.loads(sheet.read_text(encoding="utf-8"))), indent=2))
