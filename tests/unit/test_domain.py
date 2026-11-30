from __future__ import annotations

from datetime import date
from typing import get_args

from domain.discovery import RequestDraft, drop_past_dates
from utils.domain import SEARCH_DOMAINS, SearchTask


def test_every_search_task_has_an_allowlist_entry():
    assert set(SEARCH_DOMAINS) == set(get_args(SearchTask))


def test_allowlist_entries_are_bare_domains():
    for task, domains in SEARCH_DOMAINS.items():
        for domain in domains:
            assert "/" not in domain and ":" not in domain and "." in domain, (task, domain)
        assert len(domains) == len(set(domains)), task


def test_drop_past_dates_removes_dates_before_today():
    draft = RequestDraft(start_date=date(2026, 11, 16), end_date=date(2026, 11, 18), length_days=3)
    result = drop_past_dates(draft, date(2026, 11, 17))
    assert (result.start_date, result.end_date, result.length_days) == (None, None, 3)


def test_drop_past_dates_keeps_future_dates():
    draft = RequestDraft(start_date=date(2026, 11, 17), end_date=date(2026, 11, 19))
    assert drop_past_dates(draft, date(2026, 11, 17)) == draft
