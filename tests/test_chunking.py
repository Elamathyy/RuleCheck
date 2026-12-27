from src.corpus import TextParser, chunk_text

META = dict(title="Fixture", date="2025-11-28", url="https://rbi.org.in/test", status="active")


def test_hierarchy_and_years():
    chunks = chunk_text("Chapter III - Digital Lending\nA. Conduct\n11. Cooling off\n"
                        "(1) A borrower may exit.\n2025 was the issue year.", META)
    assert chunks[-1].chapter == "Chapter III - Digital Lending"
    assert chunks[-1].section == "A. Conduct"
    assert chunks[-1].paragraph == "11"
    assert chunks[-1].clause == "1"
    assert "2025" in chunks[-1].text
    assert "Fixture" in chunks[-1].retrieval_text


def test_word_boundaries_and_overlap():
    chunks = chunk_text("1. " + "A borrower may exit. " * 30, META, limit=120)
    assert len(chunks) > 1
    assert all(c.text.endswith(".") and c.paragraph == "1" for c in chunks)


def test_table_and_superscript_preserved():
    parser = TextParser()
    parser.feed("<p>1. Policy</p><table><tr><td>Type</td><td>Value</td></tr></table>"
                "<p><sup>2</sup> Inserted with effect from July.</p>")
    chunks = chunk_text("".join(parser.parts), META)
    assert any(c.block_type == "table_row" for c in chunks)
    assert any(c.block_type == "footnote" for c in chunks)
