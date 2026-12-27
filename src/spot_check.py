"""Compare sampled chunk text with re-extracted, locally saved RBI originals."""
import argparse
import json
from pathlib import Path
import random
import re
import sys
from .corpus import load_chunks
from .rebuild_local import original


def normalize(text):
    return re.sub(r"\s+", " ", text).strip()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=12)
    args = parser.parse_args()
    docs = json.loads(Path("sources.json").read_text(encoding="utf-8"))
    originals = {d["url"]: normalize(original(d)[0]) for d in docs}
    chunks = load_chunks(Path("data/chunks.json"))
    sample = random.Random(42).sample(chunks, min(max(args.count, 0), len(chunks)))
    failed = 0
    for c in sample:
        found = normalize(c.text) in originals.get(c.url, "")
        failed += not found
        print(f"{'MATCH' if found else 'CHECK'} | {c.entity_type} | {c.chapter} | "
              f"para {c.paragraph} clause {c.clause or '-'} | {c.text[:85]}")
    print(f"Exact normalized text matches: {len(sample)-failed}/{len(sample)}")
    print("Text matching does not verify legal interpretation or heading assignment.")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
