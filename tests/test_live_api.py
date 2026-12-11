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
