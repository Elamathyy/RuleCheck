"""Export public RBI passages for the static, browser-only search demo."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
chunks = json.loads((root / "data/chunks.json").read_text(encoding="utf-8"))
rows = [{key: c[key] for key in ("title", "url", "entity_type", "paragraph", "chapter", "section", "text")}
        for c in chunks if c["status"] == "active" and c["paragraph"] != "unlabelled"
        and len(c["text"]) >= 50 and c["url"].startswith("https://www.rbi.org.in/")]
(root / "demo/search-index.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
print(f"Exported {len(rows)} public RBI passages.")
