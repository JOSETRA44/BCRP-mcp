"""Live check against the real BCRP API.

Skipped unless BCRP_LIVE=1, so the PR CI stays hermetic and a BCRP outage
never blocks a merge. Run by .github/workflows/live-api.yml on a schedule.
"""

import os

import pytest

from bcrp_mcp.client import BCRPClient

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("BCRP_LIVE") != "1", reason="set BCRP_LIVE=1 to call the real BCRP API"),
]


async def test_exchange_rate_series_answers_with_periods() -> None:
    async with BCRPClient() as client:
        data = await client.fetch(["PD04637PD"])
    assert data["config"]["series"], "live API returned no series metadata"
    assert data["periods"], "live API returned no periods"
    assert data["periods"][-1]["values"], "live API returned empty values"


async def test_each_value_sits_under_its_own_code() -> None:
    """Asked in reverse code order; BCRP itself would answer in ascending order."""
    from bcrp_mcp.tools.series import get_series

    async with BCRPClient() as client:
        result = await get_series(client, ["PN00500MM", "PN00178MM"], "2024-1", "2024-3")
    names = {s["code"]: s["name"] for s in result["series"]}
    assert "Crédito ME" in names["PN00500MM"], names
    assert "Circulante" in names["PN00178MM"], names


async def test_describe_reaches_back_past_the_trailing_window() -> None:
    from bcrp_mcp.tools.series import describe_series

    async with BCRPClient() as client:
        result = await describe_series(client, ["PN00196MM"])
    first_year = int(result["first_available"][-4:])
    assert first_year < 2015, result
