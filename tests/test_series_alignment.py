"""Regressions for what the live API really does with several codes.

On 2026-12-12 a single live request for
``PN00500MM-PN00178MM-PN00496MM-PN00196MM`` came back with its series in
ascending code order (Circulante, Liquidez, Crédito MN, Crédito ME), not in the
order asked for. The mock below reproduces that, using the real names and
values from that response, so a positional code → column mapping shows up as
a wrong value under the wrong code.

The same response held only the last 60 months although these series start
decades earlier: without a range BCRP answers with a trailing window, which is
why describing a series needs an explicit full-history range.
"""

from __future__ import annotations

import json

import httpx
import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from bcrp_mcp.client import BCRPClient
from bcrp_mcp.config import BCRPSettings
from bcrp_mcp.exceptions import BCRPAPIError, BCRPFrequencyError
from bcrp_mcp.periods import label_to_iso
from bcrp_mcp.server import create_app
from bcrp_mcp.tools.macro import get_macro_snapshot
from bcrp_mcp.tools.series import describe_series, get_latest, get_series

from .conftest import codes_from_url, make_payload

# Names and the last two values exactly as the live API returned them.
LIVE = {
    "PN00178MM": (
        "Liquidez de las sociedades creadoras de depósito (fin de periodo) - Circulante (millones S/)",
        {"Sep.2026": "102434.19063", "Oct.2026": "103506.209414"},
    ),
    "PN00196MM": (
        "Liquidez de las sociedades creadoras de depósito (fin de periodo) - "
        "Liquidez Total a Tipo de Cambio Constante (millones S/)",
        {"Sep.2026": "583100.00710212", "Oct.2026": "585765.68974216"},
    ),
    "PN00496MM": (
        "Crédito de las sociedades creadoras de depósito al sector privado (fin de periodo) - "
        "Crédito MN (millones S/)",
        {"Sep.2026": "363621.583108", "Oct.2026": "369283.339498"},
    ),
    "PN00500MM": (
        "Crédito de las sociedades creadoras de depósito al sector privado - fin de periodo "
        "(var% mensual) - Crédito ME",
        {"Sep.2026": "0.196903708411849", "Oct.2026": "2.67561475581843"},
    ),
}

DAILY = {
    "PD04637PD": ("Tipo de cambio - interbancario compra", {"15.Dic.26": "3.38"}),
    "PD12301MD": ("Tasa de referencia de la política monetaria", {"15.Dic.26": "4.25"}),
    "PD04650MD": ("Reservas internacionales netas", {"15.Dic.26": "90123.4"}),
    "PD04701XD": ("Cobre (cUS$ por libra)", {"15.Dic.26": "512.3"}),
    "PD38026MD": ("Índice BVL", {"15.Dic.26": "31000.5"}),
}


def bcrp_like(request: httpx.Request) -> httpx.Response:
    """Answer like the live API: series sorted by code, whatever was asked."""
    known = {**LIVE, **DAILY}
    codes = sorted(c.upper() for c in codes_from_url(request.url))
    if any(c not in known for c in codes):
        return httpx.Response(200, text="<!DOCTYPE html><html>no data</html>")
    periods = sorted({p for c in codes for p in known[c][1]}, key=label_to_iso)
    return httpx.Response(
        200,
        json=make_payload(
            [(p, [known[c][1].get(p, "n.d.") for c in codes]) for p in periods],
            series=[(known[c][0], 0) for c in codes],
            title="Liquidez de las sociedades creadoras de depósito (fin de periodo)",
        ),
    )


def by_code(result: dict) -> dict[str, tuple[str, float | None]]:
    """``code -> (name, latest value)`` read the way an agent reads the result."""
    latest = result["data"][-1]["values"]
    return {s["code"]: (s["name"], latest[i]) for i, s in enumerate(result["series"])}


async def test_values_stay_under_the_code_they_belong_to(make_client) -> None:
    client = make_client(bcrp_like)
    async with client:
        result = await get_series(client, ["PN00500MM", "PN00178MM"], "2026-9", "2026-10")

    got = by_code(result)
    assert got["PN00500MM"] == (LIVE["PN00500MM"][0], pytest.approx(2.67561475581843))
    assert got["PN00178MM"] == (LIVE["PN00178MM"][0], pytest.approx(103506.209414))


async def test_latest_keeps_the_mapping_too(make_client) -> None:
    client = make_client(bcrp_like)
    async with client:
        result = await get_latest(client, ["PN00496MM", "PN00196MM"], n_periods=1)

    got = by_code(result)
    assert got["PN00496MM"][1] == pytest.approx(369283.339498)
    assert got["PN00196MM"][1] == pytest.approx(585765.68974216)


async def test_macro_snapshot_monthly_codes_match_their_values(make_client) -> None:
    client = make_client(bcrp_like)
    async with client:
        snapshot = await get_macro_snapshot(client)

    monthly = snapshot["monthly_indicators"]
    got = by_code(monthly)
    for code, (name, values) in LIVE.items():
        assert got[code] == (name, pytest.approx(float(values["Oct.2026"]))), code


async def test_mixed_frequencies_are_refused_with_a_pointer_to_the_long_export(make_client) -> None:
    client = make_client(bcrp_like)
    async with client:
        with pytest.raises(BCRPFrequencyError, match="bcrp_get_series_long"):
            await get_series(client, ["PD04637PD", "PN00196MM"])


async def test_the_mcp_tool_returns_the_right_value_per_code() -> None:
    """Same regression, through a real MCP session as a client sees it."""
    http = httpx.AsyncClient(transport=httpx.MockTransport(bcrp_like))
    app = create_app(BCRPClient(BCRPSettings(max_retries=0), http_client=http))
    async with create_connected_server_and_client_session(app._mcp_server) as session:
        result = await session.call_tool(
            "bcrp_get_series",
            {"series_codes": ["PN00500MM", "PN00178MM"], "start_period": "2026-9", "end_period": "2026-10"},
        )
    await http.aclose()

    assert not result.isError
    got = by_code(json.loads(result.content[0].text))
    assert got["PN00500MM"][1] == pytest.approx(2.67561475581843)


# --- describe: the real available range, not the trailing window -----------

HISTORY = [
    ("Dic.1899", "n.d."),  # padding BCRP adds up to the requested start
    ("Ene.1990", "10"),
    ("Feb.1990", "n.d."),  # interior gap: a real missing observation
    ("Sep.2026", "20"),
    ("Oct.2026", "30"),
    ("Nov.2026", "n.d."),  # padding up to the requested end
]


def history_handler(request: httpx.Request) -> httpx.Response:
    """No range → last two periods only (BCRP's trailing window); range → everything."""
    parts = [p for p in request.url.path.split("/") if p]
    has_range = parts.index("json") < len(parts) - 1
    rows = HISTORY if has_range else HISTORY[-3:-1]
    return httpx.Response(200, json=make_payload([(p, [v]) for p, v in rows], series=[("Liquidez", 0)]))


async def test_describe_reports_the_full_available_range(make_client) -> None:
    client = make_client(history_handler)
    async with client:
        result = await describe_series(client, ["PN00196MM"])

    assert result["first_available"] == "Ene.1990"
    assert result["last_available"] == "Oct.2026"
    assert result["total_available_periods"] == 4
    series = result["series"][0]
    assert series["code"] == "PN00196MM"
    assert series["observations"] == 3


async def test_describe_gives_each_series_its_own_range(make_client) -> None:
    client = make_client(bcrp_like)
    async with client:
        result = await describe_series(client, ["PN00500MM", "PD04637PD"])

    first = {s["code"]: s for s in result["series"]}
    assert first["PN00500MM"]["name"] == LIVE["PN00500MM"][0]
    assert first["PN00500MM"]["first_available"] == "Sep.2026"
    assert first["PD04637PD"]["last_available"] == "15.Dic.26"
    assert first["PD04637PD"]["frequency"] == "daily"


# --- client robustness -------------------------------------------------------

# Trimmed copy of the PHP notice the live API appended after the JSON body on
# 2026-12-12 (raised by its User-Agent parser).
PHP_NOTICE = (
    "<br />\n<font size='1'><table class='xdebug-error xe-notice' dir='ltr' border='1'>"
    "<tr><th align='left' bgcolor='#f57900' colspan=\"5\">( ! ) Notice: Undefined offset: 1 in "
    "/var/www/html/estadisticas/application/views/scripts/api/index.phtml on line <i>1862</i></th></tr>"
    "</table></font>\n"
)


async def test_a_php_notice_after_the_json_body_is_ignored(make_client) -> None:
    body = json.dumps(make_payload([("Oct.2026", ["30"])])) + PHP_NOTICE
    client = make_client(lambda request: httpx.Response(200, text=body))
    async with client:
        data = await client.fetch(["PN00196MM"])
    assert data["periods"] == [{"name": "Oct.2026", "values": ["30"]}]


async def test_garbage_without_a_json_body_is_still_an_api_error(make_client) -> None:
    client = make_client(lambda request: httpx.Response(200, text="Service temporarily down"))
    async with client:
        with pytest.raises(BCRPAPIError, match="Unexpected response format"):
            await client.fetch(["PN00196MM"])


def test_client_builds_its_own_settings_when_none_are_given() -> None:
    """The weekly live test does ``BCRPClient()``; that used to be a TypeError."""
    assert BCRPClient()._settings.language in ("esp", "ing")


async def test_latest_reaches_past_the_trailing_window_when_asked_for_more(make_client) -> None:
    """Without a range BCRP serves 20 quarters; n_periods=30 must still give 30.

    Live API, 2026-12-24: bcrp_get_latest(PN03503MQ, n_periods=50) returned 20
    periods and PM05000AA returned 10, with no warning.
    """
    from bcrp_mcp.tools.series import get_latest

    quarters = [f"T{q}.{y:02d}" for y in range(10, 27) for q in range(1, 5)]
    window = [(label, ["1.0"]) for label in quarters[-20:]]
    history = [("T1.00", ["n.d."])] + [(label, ["1.0"]) for label in quarters] + [("T4.27", ["n.d."])]

    def handler(request: httpx.Request) -> httpx.Response:
        ranged = str(request.url).rstrip("/").split("/")[-1] in ("esp", "ing")
        return httpx.Response(200, json=make_payload(history if ranged else window))

    result = await get_latest(make_client(handler), ["PN03503MQ"], 30)
    assert result["count"] == 30
    assert result["last_period"] == quarters[-1], "the trailing n.d. padding must not count"
