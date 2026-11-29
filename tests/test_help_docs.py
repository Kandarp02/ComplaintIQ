"""Tests verifying downloaded consumer help documents in data/help_docs/."""

from pathlib import Path
import re

HELP_DOCS_DIR = Path("data/help_docs")
# Matches common HTML tags such as <p>, </div>, <br/>, <a href="...">
HTML_TAG_RE = re.compile(r"<[a-zA-Z/][^>]*>")


def test_help_docs_present_and_clean():
    """At least 10 clean plain-text help docs should exist with >= 500 chars each."""
    assert HELP_DOCS_DIR.exists(), f"Missing directory: {HELP_DOCS_DIR}"
    doc_files = sorted(HELP_DOCS_DIR.glob("*.txt"))
    assert len(doc_files) >= 10, f"Expected at least 10 help docs, found {len(doc_files)}"

    for path in doc_files:
        content = path.read_text(encoding="utf-8")
        lines = content.splitlines()
        assert lines, f"Empty file: {path}"
        assert lines[0].startswith("http"), f"Line 1 must start with http in {path}"

        body = "\n".join(lines[1:]).strip()
        assert len(body) >= 500, (
            f"Body too short ({len(body)} chars) in {path}; expected >= 500"
        )
        assert not HTML_TAG_RE.search(content), f"Found HTML tags in {path}"
