"""Catalog search as an agent types it: no accents, several words."""

from __future__ import annotations

import re

import pytest

from bcrp_mcp.catalog import CATALOG, search_catalog
from bcrp_mcp.tools import catalog as catalog_tool

TOTAL = sum(len(v) for v in CATALOG.values())


def codes(query: str, **kwargs: str) -> list[str]:
    return [r["code"] for r in search_catalog(query, **kwargs)]


def test_accents_are_optional() -> None:
    assert "PN00496MM" in codes("credito")
    assert codes("credito") == codes("crédito") == codes("CRÉDITO")


def test_every_word_must_match_so_filler_words_do_not_flood_the_results() -> None:
    found = codes("tipo de cambio")
    assert "PD04637PD" in found
    assert "PD04701XD" not in found, "copper price matched only because of 'de'"
    assert len(found) < TOTAL / 2


def test_a_multiword_query_narrows_instead_of_widening() -> None:
    assert codes("tasa referencia") == ["PD12301MD"]
    assert set(codes("reservas internacionales")) <= set(codes("reservas"))


def test_frequency_and_category_filters_still_apply() -> None:
    assert all(r["frequency"] == "daily" for r in search_catalog("tasa", frequency="daily"))
    assert all(r["category"].startswith("exchange") for r in search_catalog("cambio", category="exchange"))


def test_a_query_of_only_filler_words_matches_nothing_rather_than_everything() -> None:
    assert codes("de la") == []


@pytest.mark.parametrize(
    "query",
    re.findall(r"- '([^']+)' →", catalog_tool._DESCRIPTION),
)
def test_examples_advertised_in_the_tool_description_find_something(query: str) -> None:
    assert codes(query), f"the tool description promises results for {query!r}"


def test_the_description_examples_are_actually_collected() -> None:
    """Guard the parametrised test above against silently collecting nothing."""
    assert len(re.findall(r"- '([^']+)' →", catalog_tool._DESCRIPTION)) >= 8
