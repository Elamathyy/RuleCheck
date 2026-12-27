"""Re-extract the configured RBI originals already downloaded to data/."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import io
import json
import re
from .corpus import TextParser, chunk_text


def original(meta, root=Path("data")):
    key = sha256(meta["url"].encode()).hexdigest()[:20]
    html, pdf = root / (key + ".html"), root / (key + ".pdf")
    if html.exists():
        raw = html.read_bytes()
        match = re.search(rb"charset\s*=\s*['\"]?([\w-]+)", raw[:10000], re.I)
        charset = match.group(1).decode("ascii") if match else "utf-8"
        parser = TextParser()
        parser.feed(raw.decode(charset, errors="strict"))
        return "".join(parser.parts), html
    if pdf.exists():
        import pdfplumber
        with pdfplumber.open(io.BytesIO(pdf.read_bytes())) as doc:
            return "\n".join(page.extract_text() or "" for page in doc.pages), pdf
    raise FileNotFoundError(f"Original not found for {meta['title']}; run ingest first.")


def rebuild():
    docs = json.loads(Path("sources.json").read_text(encoding="utf-8"))
    chunks = []
    for meta in docs:
        text, path = original(meta)
        path.with_suffix(".txt").write_text(text, encoding="utf-8")
        chunks.extend(chunk_text(text, meta))
    Path("data/chunks.json").write_text(
        json.dumps([asdict(c) for c in chunks], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rebuilt {len(chunks)} chunks from {len(docs)} originals.")


if __name__ == "__main__":
    rebuild()
