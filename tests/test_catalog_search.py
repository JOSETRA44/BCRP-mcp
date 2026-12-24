"""Catalog search as an agent types it: no accents, several words."""

from __future__ import annotations

import json
import re
from pathlib import Path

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


# --- Catalog labels against what BCRP itself says each code is --------------
#
# The fixture is the live API's answer for every catalogued code, recorded on
# 2026-12-24. Before that day the catalog sold PN00190MM ("Liquidez en
# Dólares, millones US$") as liquidity in soles, PD04721XD (a daily % change)
# as the Dow Jones index level, and PN03502MQ/PN03504MQ/PN03505MQ under each
# other's names. tests/test_live_api.py repeats this check against the live
# API on a schedule, so a later BCRP rename surfaces there.

FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures" / "catalog_api_names.json").read_text(encoding="utf-8")
)["series"]
ENTRIES = [entry for series in CATALOG.values() for entry in series]


def official_name(code: str) -> str:
    """The API's series name without the table title BCRP prefixes it with."""
    api = FIXTURE[code]
    return api["name"].removeprefix(api["title"] + " - ")


@pytest.mark.parametrize("entry", ENTRIES, ids=[e["code"] for e in ENTRIES])
def test_every_catalog_name_is_the_name_bcrp_gives_that_code(entry: dict[str, str]) -> None:
    assert entry["code"] in FIXTURE, f"{entry['code']} did not answer with data on the live API"
    assert entry["name"] == official_name(entry["code"])


def test_catalog_codes_are_unique_and_names_never_repeat() -> None:
    codes_ = [e["code"] for e in ENTRIES]
    names = [e["name"] for e in ENTRIES]
    assert len(codes_) == len(set(codes_))
    assert len(names) == len(set(names)), "two codes advertised under one name"


@pytest.mark.parametrize("entry", ENTRIES, ids=[e["code"] for e in ENTRIES])
def test_a_unit_written_in_the_official_name_is_the_catalog_unit(entry: dict[str, str]) -> None:
    name = official_name(entry["code"]).lower()
    unit = entry["unit"].lower()
    if "millones us$" in name:
        assert unit == "millones us$"
    elif "millones s/" in name:
        assert unit == "millones s/"
    if "var%" in name or "crecimiento" in name:
        assert unit.startswith("var. %")
