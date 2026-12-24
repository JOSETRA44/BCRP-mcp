import asyncio
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import BCRPClient
from ..exceptions import BCRPError, BCRPFrequencyError, BCRPValidationError, mcp_error
from ..formatters import (
    _detect_frequency,
    format_latest_response,
    format_series_response,
    merge_by_period,
    trim_padding,
)
from ..periods import frequency_from_code, full_history_range

# How many single-code requests run at once when one call asks for several
# codes. Small on purpose: BCRP is a public service, not a bulk endpoint.
FETCH_CONCURRENCY = 4

# ---------------------------------------------------------------------------
# Core logic — shared by the MCP tools below and by `bcrp_mcp.cli`.
# Keeping fetch/validate/format here means the CLI and the MCP server can
# never drift: both transports call the exact same functions.
# ---------------------------------------------------------------------------


def _check_same_frequency(series_codes: list[str]) -> None:
    """Refuse codes whose suffixes name different frequencies.

    Codes with an unrecognised suffix are let through: the check only stops
    combinations we know cannot share one period axis.
    """
    known = {frequency_from_code(c) for c in series_codes} - {"unknown"}
    if len(known) > 1:
        raise BCRPFrequencyError(
            f"These codes mix frequencies ({', '.join(sorted(known))}): {', '.join(series_codes)}. "
            "Use bcrp_get_series_long (CLI: `bcrp series export`) for mixed frequencies, "
            "or make one call per frequency.",
            hint="Use bcrp_get_series_long / `bcrp series export`, or one call per frequency.",
        )


async def fetch_aligned(
    client: BCRPClient,
    series_codes: list[str],
    start_period: str | None = None,
    end_period: str | None = None,
    language: str = "esp",
) -> dict[str, Any]:
    """A raw BCRP body whose ``config.series[i]`` really is ``series_codes[i]``.

    BCRP reorders series in a multi-code request and names them without their
    codes, so each code is fetched on its own (``FETCH_CONCURRENCY`` at a time,
    each one cached) and the bodies are merged by period.
    """
    if len(series_codes) == 1:
        return await client.fetch(series_codes, start_period, end_period, language)

    sem = asyncio.Semaphore(FETCH_CONCURRENCY)

    async def one(code: str) -> dict[str, Any]:
        async with sem:
            return await client.fetch([code], start_period, end_period, language)

    bodies = await asyncio.gather(*(one(code) for code in series_codes))
    return merge_by_period(list(bodies))


async def get_series(
    client: BCRPClient,
    series_codes: list[str],
    start_period: str | None = None,
    end_period: str | None = None,
    language: str = "esp",
) -> dict:
    """Fetch and format time series data for 1-10 same-frequency BCRP series."""
    if len(series_codes) > 10:
        raise BCRPValidationError("Maximum 10 series codes per request.")
    if end_period and not start_period:
        raise BCRPValidationError("Provide start_period when specifying end_period.")
    _check_same_frequency(series_codes)

    raw = await fetch_aligned(client, series_codes, start_period, end_period, language)
    result = format_series_response(raw, series_codes)
    if result.get("count", 0) == 0:
        return {
            **result,
            "warning": (
                "No data returned for the specified period range. "
                "The series may be discontinued or the period range may be out of bounds. "
                "Try omitting start_period/end_period to get the latest available data."
            ),
        }
    return result


async def get_latest(
    client: BCRPClient,
    series_codes: list[str],
    n_periods: int = 5,
    language: str = "esp",
) -> dict:
    """Fetch the most recent `n_periods` data points for 1-10 same-frequency series."""
    if len(series_codes) > 10:
        raise BCRPValidationError("Maximum 10 series codes per request.")
    _check_same_frequency(series_codes)

    raw = await fetch_aligned(client, series_codes, language=language)
    if len(raw.get("periods", [])) < n_periods:
        # Without a range BCRP serves only a trailing window (20 quarters, 10
        # years on the live API, 2026-12-24), so a longer ask needs the full
        # history, minus the n.d. padding BCRP adds around it.
        start, end = full_history_range(frequency_from_code(series_codes[0]))
        raw = await fetch_aligned(client, series_codes, start, end, language)
        values = [p.get("values") or [] for p in raw.get("periods", [])]
        has_data = [any(v not in ("n.d.", "") for v in row) for row in values]
        if any(has_data):
            first = has_data.index(True)
            last = len(has_data) - has_data[::-1].index(True)
            raw = {**raw, "periods": raw["periods"][first:last]}
    return format_latest_response(raw, series_codes, n_periods)


async def _describe_one(client: BCRPClient, code: str, language: str) -> dict[str, Any]:
    """Name and real available range of one series.

    A request without a range only returns BCRP's trailing window (about 60
    months or 97 days), so the series' whole history is requested instead and
    the ``n.d.`` padding BCRP adds at both ends is trimmed.
    """
    start, end = full_history_range(frequency_from_code(code))
    raw = await client.fetch([code], start, end, language)
    formatted = format_series_response(raw, [code])
    data = trim_padding(formatted.get("data", []))

    meta = formatted["series"][0] if formatted.get("series") else {"code": code.upper()}
    entry: dict[str, Any] = {
        **meta,
        "frequency": _detect_frequency(data[0]["period"]) if data else frequency_from_code(code),
        "periods": len(data),
        "observations": sum(1 for p in data if p["values"] and p["values"][0] is not None),
    }
    if data:
        entry["first_available"] = data[0]["period"]
        entry["last_available"] = data[-1]["period"]
    return {"title": formatted.get("title", ""), "series": entry}


async def describe_series(
    client: BCRPClient,
    series_codes: list[str],
    language: str = "esp",
) -> dict:
    """Name, frequency and real available range of 1-10 series (any mix of frequencies)."""
    if len(series_codes) > 10:
        raise BCRPValidationError("Maximum 10 series codes per request.")

    sem = asyncio.Semaphore(FETCH_CONCURRENCY)

    async def one(code: str) -> dict[str, Any]:
        async with sem:
            return await _describe_one(client, code, language)

    described = await asyncio.gather(*(one(code) for code in series_codes))
    series = [d["series"] for d in described]
    frequencies = {s["frequency"] for s in series}

    result: dict[str, Any] = {
        "title": described[0]["title"],
        "frequency": frequencies.pop() if len(frequencies) == 1 else "mixed",
        "series": series,
    }
    if len(series) == 1:
        # One series: lift its range to the top level, where it always was.
        only = series[0]
        result["first_available"] = only.get("first_available")
        result["last_available"] = only.get("last_available")
        result["total_available_periods"] = only["periods"]
    return {k: v for k, v in result.items() if v not in (None, "", [], {})}


# ---------------------------------------------------------------------------
# MCP tool wrappers — thin adapters that translate the core functions'
# domain exceptions into ToolError for the MCP protocol.
# ---------------------------------------------------------------------------


def register_series_tools(mcp: FastMCP, client: BCRPClient) -> None:

    @mcp.tool(
        name="bcrp_get_series",
        description=(
            "Fetch time series data from the BCRP (Banco Central de Reserva del Perú) API.\n\n"
            "Accepts 1–10 series codes of the SAME frequency. Series codes can be found using\n"
            "`bcrp_search_catalog` or the `bcrp://series-catalog` resource.\n\n"
            "**Period format by frequency:**\n"
            "- Monthly: `YYYY-M` (e.g. `2024-1` = January 2024, `2024-12` = December 2024)\n"
            "- Quarterly: `YYYY-Q` (e.g. `2024-1` = Q1 2024, `2024-4` = Q4 2024)\n"
            "- Daily: `DD-MM-YYYY` (e.g. `01-01-2025`)\n"
            "- Annual: `YYYY` (e.g. `2024`)\n"
            "- A bare year `YYYY` works at every frequency (start = its first period, end = its last).\n"
            "- Leave both periods empty to get the most recent available data.\n"
            "A period that does not fit the codes' frequency, or a range that ends before it\n"
            "starts, is refused with a `[usage]` error instead of being sent to BCRP.\n\n"
            "**Important:** All series in one call must have the same frequency (all daily, all monthly, etc.).\n"
            "Need MORE than 10 series, or a mix of frequencies? Use `bcrp_get_series_long`\n"
            "instead — up to 50 codes of any frequencies, returned as one tidy long table.\n\n"
            "Several codes are fetched one by one and merged, so each value is always under\n"
            "its own code. Responses are cached, so repeating a query is cheap.\n"
            "`count: 0` with a `warning` means the code is valid but has no data in that range;\n"
            "an unknown code is an error starting with `[not_found]`. Missing observations\n"
            "inside the range come back as `null` (BCRP's `n.d.`), never as invented values.\n\n"
            "**Example codes:** PD04637PD (exchange rate), PD12301MD (policy rate), "
            "PN00196MM (total liquidity), PN03503MQ (nominal GDP, avg % change)"
        ),
    )
    async def bcrp_get_series(
        series_codes: Annotated[
            list[str],
            Field(
                description="List of 1–10 BCRP series codes (same frequency). "
                            "E.g. ['PD04637PD', 'PD12301MD']",
                min_length=1,
                max_length=10,
            ),
        ],
        start_period: Annotated[
            str | None,
            Field(
                default=None,
                description=(
                    "Start of date range. Format depends on series frequency:\n"
                    "- Monthly: YYYY-M (e.g. '2020-1')\n"
                    "- Quarterly: YYYY-Q (e.g. '2020-1')\n"
                    "- Daily: DD-MM-YYYY (e.g. '01-01-2025')\n"
                    "- Annual: YYYY; a bare YYYY also works for every other frequency.\n"
                    "Leave empty for most recent data."
                ),
            ),
        ] = None,
        end_period: Annotated[
            str | None,
            Field(
                default=None,
                description="End of date range. Same format as start_period.",
            ),
        ] = None,
        language: Annotated[
            str,
            Field(
                default="esp",
                description="Language for series names: 'esp' (Spanish) or 'ing' (English)",
                pattern="^(esp|ing)$",
            ),
        ] = "esp",
    ) -> dict:
        try:
            return await get_series(client, series_codes, start_period, end_period, language)
        except BCRPError as exc:
            raise mcp_error(exc) from exc

    @mcp.tool(
        name="bcrp_get_latest",
        description=(
            "Get the most recent data points for 1–10 BCRP series (same frequency).\n\n"
            "Convenience wrapper around `bcrp_get_series` that fetches latest data without\n"
            "specifying a date range, then returns only the last `n_periods` values.\n\n"
            "Prefer this over `bcrp_get_series` when the question is \"what is it now?\" —\n"
            "today's exchange rate, the current policy rate. Use `bcrp_get_series` for a\n"
            "specific historical window, and `bcrp_get_series_long` for many series at once\n"
            "or mixed frequencies.\n\n"
            "Results are cached; `n_periods` accepts 1–50 and defaults to 5. When BCRP's\n"
            "recent window is shorter than that (it serves 20 quarters, 10 years), the full\n"
            "history is fetched instead, so the count asked for is the count returned when\n"
            "the series has that many periods.\n\n"
            "**Example codes:**\n"
            "- Daily rates/prices: PD04637PD, PD12301MD, PD04650MD, PD04701XD\n"
            "- Monthly monetary: PN00196MM, PN00496MM, PN00178MM\n"
            "- Quarterly growth: PN03503MQ, PN03501MQ"
        ),
    )
    async def bcrp_get_latest(
        series_codes: Annotated[
            list[str],
            Field(
                description="List of 1–10 BCRP series codes (same frequency)",
                min_length=1,
                max_length=10,
            ),
        ],
        n_periods: Annotated[
            int,
            Field(
                default=5,
                ge=1,
                le=50,
                description="Number of most recent periods to return (1–50). Default: 5.",
            ),
        ] = 5,
        language: Annotated[
            str,
            Field(default="esp", description="'esp' (Spanish) or 'ing' (English)"),
        ] = "esp",
    ) -> dict:
        try:
            return await get_latest(client, series_codes, n_periods, language)
        except BCRPError as exc:
            raise mcp_error(exc) from exc

    @mcp.tool(
        name="bcrp_describe_series",
        description=(
            "Get metadata about 1–10 BCRP series (frequencies may be mixed).\n\n"
            "Returns, per series: name, frequency, decimal precision, the first and last\n"
            "period with data in its whole published history, and how many periods carry\n"
            "a value. It downloads each series' full history once (then cached), so it is\n"
            "slower than `bcrp_get_latest` on long daily series.\n"
            "Use this to verify series codes exist and understand what they measure before\n"
            "fetching large date ranges with `bcrp_get_series`."
        ),
    )
    async def bcrp_describe_series(
        series_codes: Annotated[
            list[str],
            Field(
                description="List of 1–10 BCRP series codes to describe",
                min_length=1,
                max_length=10,
            ),
        ],
        language: Annotated[
            str,
            Field(default="esp", description="'esp' (Spanish) or 'ing' (English)"),
        ] = "esp",
    ) -> dict:
        try:
            return await describe_series(client, series_codes, language)
        except BCRPError as exc:
            raise mcp_error(exc) from exc
