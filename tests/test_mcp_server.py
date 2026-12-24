"""The MCP surface an agent actually sees, exercised over a real MCP session.

These run the full protocol (initialize, list, call) through the SDK's
in-memory transport, with HTTP mocked, so they check what a client receives
rather than what the registration code intends.
"""

from __future__ import annotations

import json
import re
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from bcrp_mcp.client import BCRPClient
from bcrp_mcp.config import BCRPSettings
from bcrp_mcp.server import create_app, main

from .conftest import make_payload, payload_handler

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_TOOLS = {
    "bcrp_get_series",
    "bcrp_get_latest",
    "bcrp_get_series_long",
    "bcrp_describe_series",
    "bcrp_search_catalog",
    "bcrp_list_catalog_categories",
    "bcrp_get_macro_snapshot",
}
EXPECTED_PROMPTS = {
    "inflation_and_monetary_analysis",
    "exchange_rate_analysis",
    "economic_growth_analysis",
}
EXPECTED_RESOURCES = {"bcrp://api-guide", "bcrp://period-formats", "bcrp://series-catalog"}


@asynccontextmanager
async def mcp_session(handler=None):
    # A context manager rather than an async fixture: the SDK's task groups
    # must be entered and exited in the same task, which pytest-asyncio
    # fixtures do not guarantee.
    http = httpx.AsyncClient(
        transport=httpx.MockTransport(
            handler or payload_handler(make_payload([("Ene.2024", ["3.5"]), ("Feb.2024", ["3.7"])]))
        )
    )
    client = BCRPClient(BCRPSettings(max_retries=0), http_client=http)
    app = create_app(client)
    async with create_connected_server_and_client_session(app._mcp_server) as s:
        yield s
    await http.aclose()


async def test_the_advertised_tools_prompts_and_resources_are_served() -> None:
    async with mcp_session() as session:
        tools = {t.name for t in (await session.list_tools()).tools}
        prompts = {p.name for p in (await session.list_prompts()).prompts}
        resources = {str(r.uri) for r in (await session.list_resources()).resources}
    assert tools == EXPECTED_TOOLS
    assert prompts == EXPECTED_PROMPTS
    assert resources == EXPECTED_RESOURCES


async def test_catalog_search_returns_real_codes() -> None:
    async with mcp_session() as session:
        result = await session.call_tool("bcrp_search_catalog", {"query": "tipo de cambio"})
    assert not result.isError
    payload = json.loads(result.content[0].text)
    codes = {r["code"] for r in payload["results"]}
    assert "PD04637PD" in codes


async def test_a_data_tool_returns_the_mocked_values() -> None:
    async with mcp_session() as session:
        result = await session.call_tool(
            "bcrp_get_latest", {"series_codes": ["PN01288PM"], "n_periods": 1}
        )
    assert not result.isError
    payload = json.loads(result.content[0].text)
    assert payload["series"][0]["code"] == "PN01288PM"
    assert payload["data"] == [{"period": "Feb.2024", "values": [3.7]}]


def unknown_code_handler(request: httpx.Request) -> httpx.Response:
    """PN00196MM exists; any other code gets BCRP's HTML "unknown code" page."""
    if "PN00196MM" in str(request.url):
        return httpx.Response(200, json=make_payload([("Ene.2024", ["3.5"])]))
    return httpx.Response(200, text="<!DOCTYPE html><html></html>")


@pytest.mark.parametrize(
    "args,code",
    [
        ({"series_codes": ["PN99999MM"]}, "[not_found]"),
        ({"series_codes": ["PN00196MM"], "start_period": "2024-12", "end_period": "2024-1"}, "[usage]"),
        ({"series_codes": ["PN00196MM"], "start_period": "01-01-2024", "end_period": "31-03-2024"}, "[usage]"),
    ],
)
async def test_an_unknown_code_and_a_bad_range_are_told_apart(args, code) -> None:
    # Before 2026-12-24 the bad ranges came back as an empty, successful result
    # or as "Series not found", and no error carried a machine-readable code.
    async with mcp_session(unknown_code_handler) as session:
        result = await session.call_tool("bcrp_get_series", args)
    assert result.isError
    # FastMCP prefixes "Error executing tool <name>: "; the code comes right after.
    assert result.content[0].text.split(": ", 1)[1].startswith(code), result.content[0].text


async def test_a_long_export_says_which_series_it_left_out() -> None:
    async with mcp_session(unknown_code_handler) as session:
        result = await session.call_tool(
            "bcrp_get_series_long", {"series_codes": ["PN00196MM", "PN99999MM"]}
        )
    payload = json.loads(result.content[0].text)
    assert payload["series_codes"] == ["PN00196MM"]
    assert [s["series_code"] for s in payload["skipped"]] == ["PN99999MM"]
    assert payload["skipped"][0]["error"] == "not_found"
    assert "warning" in payload


async def test_english_quarters_are_quarterly_and_dated() -> None:
    # language="ing" labels quarters Q1.24 (live API, 2026-12-24); they used to
    # come back as frequency "monthly" with date null.
    handler = payload_handler(make_payload([("Q1.24", ["6.17"]), ("Q2.24", ["9.29"])]))
    async with mcp_session(handler) as session:
        series = await session.call_tool(
            "bcrp_get_series",
            {"series_codes": ["PN03503MQ"], "start_period": "2024-1", "end_period": "2024-2", "language": "ing"},
        )
        long = await session.call_tool(
            "bcrp_get_series_long",
            {"series_codes": ["PN03503MQ"], "start_period": "2024-1", "end_period": "2024-2", "language": "ing"},
        )
    assert json.loads(series.content[0].text)["frequency"] == "quarterly"
    assert [r["date"] for r in json.loads(long.content[0].text)["rows"]] == ["2024-Q1", "2024-Q2"]


async def test_period_format_resource_is_readable() -> None:
    async with mcp_session() as session:
        result = await session.read_resource("bcrp://period-formats")
    assert "YYYY" in result.contents[0].text


def test_readme_tool_table_matches_the_server() -> None:
    """The README's tool table is the public contract; keep it truthful."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    documented = set(re.findall(r"^\| `(bcrp_\w+)` \|", readme, re.M))
    assert documented == EXPECTED_TOOLS


def test_help_and_version_do_not_start_the_server(capsys) -> None:
    from bcrp_mcp import __version__

    with pytest.raises(SystemExit) as info:
        main(["--version"])
    assert info.value.code == 0
    assert capsys.readouterr().out.strip() == f"bcrp-mcp {__version__}"

    with pytest.raises(SystemExit) as info:
        main(["--help"])
    assert info.value.code == 0
    assert "usage: bcrp-mcp" in capsys.readouterr().out


def test_bcrp_serve_does_not_forward_its_argv_to_the_server(monkeypatch) -> None:
    """`bcrp serve` must start the server even though argv[1] is 'serve'."""
    import bcrp_mcp.server as server
    from bcrp_mcp.cli import app as cli_app

    seen: list[list[str] | None] = []
    monkeypatch.setattr(server, "main", lambda argv=None: seen.append(argv))
    monkeypatch.setattr("sys.argv", ["bcrp", "serve"])
    cli_app.main(["serve"])
    assert seen == [[]]


def test_the_server_announces_its_own_version_not_the_sdks() -> None:
    """Clients read serverInfo.version; it used to report the `mcp` SDK's version."""
    from bcrp_mcp import __version__

    app = create_app(BCRPClient(BCRPSettings()))
    assert app._mcp_server.create_initialization_options().server_version == __version__
