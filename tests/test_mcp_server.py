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
async def mcp_session():
    # A context manager rather than an async fixture: the SDK's task groups
    # must be entered and exited in the same task, which pytest-asyncio
    # fixtures do not guarantee.
    http = httpx.AsyncClient(
        transport=httpx.MockTransport(
            payload_handler(make_payload([("Ene.2024", ["3.5"]), ("Feb.2024", ["3.7"])]))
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
