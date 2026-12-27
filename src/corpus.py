"""RBI-only document ingestion and paragraph-aware chunking."""
from dataclasses import dataclass, asdict
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import build_opener, HTTPRedirectHandler, Request
import json
import re


def rbi_url(url: str) -> bool:
    p = urlparse(url)
    return p.scheme == "https" and p.hostname in {"rbi.org.in", "www.rbi.org.in"} and not p.username


class RBIOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not rbi_url(newurl):
            raise ValueError("Redirect outside RBI blocked")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav", "header", "footer"):
            self.hidden += 1
        if tag in ("p", "br", "div", "tr", "li", "h1", "h2", "h3", "h4"):
            self.parts.append("\n")
        if tag in ("td", "th"):
            self.parts.append(" | ")
        if tag == "sup":
            self.parts.append("[sup:")

    def handle_endtag(self, tag):
        if tag == "sup":
            self.parts.append("]")
        if tag in ("script", "style", "nav", "header", "footer") and self.hidden:
            self.hidden -= 1
        if tag in ("p", "div", "tr", "li", "h1", "h2", "h3", "h4"):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


@dataclass
class Chunk:
    id: str
    title: str
    date: str
    url: str
    status: str
    paragraph: str
    section: str
    text: str
    entity_type: str = "unknown"
    effective_date: str = ""
    superseded_by: str = ""
    last_checked: str = ""
    chapter: str = ""
    clause: str = ""
    block_type: str = "text"

    @property
    def retrieval_text(self):
        return " | ".join(x for x in (self.title, self.chapter, self.section,
                                        self.paragraph, self.clause, self.text) if x)


def chunk_text(text: str, meta: dict, limit: int = 1400) -> list[Chunk]:
    """Preserve RBI headings and numbered clauses; split long blocks at word boundaries."""
    if limit < 100:
        raise ValueError("Chunk limit must be at least 100 characters")
    chapter, section, para, clause, buffer = "", "", "unlabelled", "", []
    block_type = "text"
    result = []
    lines = [re.sub(r"\s+", " ", raw).strip() for raw in text.splitlines()]
    # Master directions often repeat chapter headings in a table of contents.
    starts = [i for i, line in enumerate(lines)
              if re.match(r"^Chapter\s+I\s*[-–:—]\s*Preliminary\b", line, re.I)]
    if len(starts) > 1:
        lines = lines[starts[-1]:]

    def parts(content):
        if len(content) <= limit:
            return [content]
        # Prefer sentence boundaries. Long sentences fall back to word boundaries.
        units = re.split(r"(?<=[.!?;])\s+(?=[A-Z(])", content)
        words = []
        for unit in units:
            while len(unit) > limit:
                cut = unit.rfind(" ", 0, limit + 1)
                if cut <= 0:
                    cut = len(unit)  # An indivisible token is kept intact.
                words.append(unit[:cut].strip())
                unit = unit[cut:].strip()
            if unit:
                words.append(unit)
        out, current = [], ""
        for unit in words:
            if current and len(current) + 1 + len(unit) > limit:
                out.append(current)
                # Repeat a short final sentence when it fits in the next chunk.
                tail = re.split(r"(?<=[.!?;])\s+", current)[-1]
                current = tail if len(tail) <= min(160, limit // 4) and len(tail) + 1 + len(unit) <= limit else ""
            current = (current + " " + unit).strip()
        if current:
            out.append(current)
        return out

    def flush():
        if not buffer:
            return
        content = " ".join(buffer).strip()
        for part in parts(content):
            if part:
                ident = sha256(f"{meta['url']}|{para}|{len(result)}|{part}".encode()).hexdigest()
                result.append(Chunk(ident, meta["title"], meta["date"], meta["url"],
                                    meta["status"], para, section, part,
                                    meta.get("entity_type", "unknown"), meta.get("effective_date", ""),
                                    meta.get("superseded_by", ""), meta.get("last_checked", ""),
                                    chapter, clause, block_type))
        buffer.clear()

    for line in lines:
        if not line:
            continue
        # RBI uses single-cell tables for page layout as well as real data tables.
        if line.startswith("| ") and line.count("|") == 1:
            line = line[2:].strip()
        if not line or re.fullmatch(r"\*{3,}", line):
            continue
        if line.count(" | ") >= 2 or line.startswith("| ") and line.count("|") >= 2:
            flush()
            block_type = "table_row"
            buffer.append(line)
            flush()
            block_type = "text"
            continue
        if re.match(r"^\[sup:\d+\]\s*(Inserted|Deleted|Substituted|Amended|With effect)", line, re.I):
            flush()
            block_type = "footnote"
            buffer.append(line)
            flush()
            block_type = "text"
            continue
        chap = re.match(r"^Chapter\s+[IVXLC]+[A-Z]?\s*[-–:—]", line, re.I)
        head = re.match(r"^[A-Z]\.\s+\S", line) and len(line) < 160
        standalone = re.fullmatch(r"([1-9]\d{0,2}[A-Z]?)\.", line)
        numbered = re.match(r"^([1-9]\d{0,2}[A-Z]?)\.\s+(.+)", line)
        sub = re.match(r"^\(([a-z]{1,5}|\d{1,2})\)\s+(.+)", line, re.I)
        if chap:
            flush()
            chapter, section, para, clause = line, "", "unlabelled", ""
        elif head:
            flush()
            section, para, clause = line, "unlabelled", ""
        elif standalone:
            flush()
            para, clause = standalone.group(1), ""
        elif numbered:
            flush()
            para, clause = numbered.group(1), ""
            buffer.append(numbered.group(2))
        elif sub:
            flush()
            label = sub.group(1)
            if clause.split(".")[0].isdigit() and not label.isdigit():
                clause = clause.split(".")[0] + "." + label
            else:
                clause = label
            buffer.append(sub.group(2))
        elif len(line) < 100 and (line.isupper() or re.match(r"^(Section|Annex)\b", line, re.I)):
            flush()
            section = line
        else:
            buffer.append(line)
    flush()
    return result


def download(meta: dict, root: Path) -> list[Chunk]:
    if not rbi_url(meta["url"]):
        raise ValueError("Only HTTPS RBI documents are accepted")
    if meta["status"] not in {"active", "amended", "replaced", "unverified"}:
        raise ValueError("Invalid document status")
    req = Request(meta["url"], headers={"User-Agent": "RuleCheck/1.0 research contact"})
    with build_opener(RBIOnly()).open(req, timeout=45) as response:
        if not rbi_url(response.url):
            raise ValueError("Non-RBI response")
        data = response.read(20_000_001)
        if len(data) > 20_000_000:
            raise ValueError("Document exceeds size limit")
        content_type = response.headers.get("Content-Type", "")
        charset = response.headers.get_content_charset() or "utf-8"
    root.mkdir(parents=True, exist_ok=True)
    key = sha256(meta["url"].encode()).hexdigest()[:20]
    if data.startswith(b"%PDF"):
        import pdfplumber
        import io
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        ext = ".pdf"
    elif "html" in content_type.lower() or b"<html" in data[:1000].lower():
        parser = TextParser()
        parser.feed(data.decode(charset, errors="replace"))
        text = "".join(parser.parts)
        ext = ".html"
    else:
        raise ValueError("Expected an RBI HTML or PDF document")
    chunks = chunk_text(text, meta)
    if not chunks or sum(len(c.text) for c in chunks) < 300:
        raise ValueError("Insufficient extracted text; inspect source manually")
    (root / (key + ext)).write_bytes(data)
    (root / (key + ".txt")).write_text(text, encoding="utf-8")
    return chunks


def load_chunks(path: Path) -> list[Chunk]:
    return [Chunk(**row) for row in json.loads(path.read_text(encoding="utf-8"))]


def ingest(manifest: Path, root: Path):
    documents = json.loads(manifest.read_text(encoding="utf-8"))
    chunks = []
    for doc in documents:
        chunks.extend(download(doc, root))
    (root / "chunks.json").write_text(json.dumps([asdict(c) for c in chunks],
                                                ensure_ascii=False, indent=2), encoding="utf-8")
    return len(chunks)


if __name__ == "__main__":
    print("Chunks:", ingest(Path("sources.json"), Path("data")))
