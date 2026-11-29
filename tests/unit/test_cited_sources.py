from __future__ import annotations

from datetime import UTC, datetime

from db.repositories.research import SourceRow
from orchestration.flows.advice import cited_sources, numbered_results_text


# A saved chat source with the given id, title, url and snippet
def row(id: int, title: str | None, url: str | None, snippet: str = "s") -> SourceRow:
    return SourceRow(
        id, None, None, "chat", None, title, url, snippet, datetime(2026, 1, 1, tzinfo=UTC)
    )


def test_cited_sources_number_from_one_in_saved_order():
    got = [c for c, _ in cited_sources([row(1, "A", "https://a.vn"), row(9, "B", "https://b.vn")])]
    assert got == [
        {"n": 1, "title": "A", "url": "https://a.vn"},
        {"n": 2, "title": "B", "url": "https://b.vn"},
    ]


def test_cited_sources_drop_missing_and_non_http_urls_before_numbering():
    rows = [row(1, "X", None), row(2, "Y", "javascript:alert(1)"), row(3, "Z", "http://z.vn")]
    assert [c for c, _ in cited_sources(rows)] == [{"n": 1, "title": "Z", "url": "http://z.vn"}]


def test_numbered_results_text_uses_the_citation_numbers():
    cited = cited_sources([row(42, "Train guide", "https://example.com/t", "Bus 350000")])
    assert numbered_results_text(cited) == (
        '<result n="1" title="Train guide" url="https://example.com/t">Bus 350000</result>'
    )
