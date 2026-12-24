from mcp.server.fastmcp import FastMCP

from ..catalog import CATALOG

API_GUIDE = """\
# BCRP API Developer Guide

## Overview

**BCRPData** (https://estadisticas.bcrp.gob.pe) is the Banco Central de Reserva del Perú's
open statistics database. No API key or authentication is required — it is fully public.

## Base URL

```
https://estadisticas.bcrp.gob.pe/estadisticas/series/api/
```

## GET Request Structure

```
/api/{series_codes}/json/{start_period}/{end_period}/{language}
```

Only `{series_codes}` is required. All other parameters are optional.

## Parameters

| Parameter | Required | Values | Notes |
|-----------|:--------:|--------|-------|
| `series_codes` | **Yes** | Code1-Code2-... | 1–10 codes, hyphen-separated, same frequency |
| `format` | No | json, xml, csv, txt, xls, html | Default: html; use **json** for MCP |
| `start_period` | No | See period formats below | Omit for most recent data |
| `end_period` | No | Same format as start | Requires start_period |
| `language` | No | `esp`, `ing` | Default: esp (Spanish) |

## Period Format by Frequency

| Frequency | Format | Examples |
|-----------|--------|---------|
| **Daily** | `YYYY-M-D` | `2025-1-1`, `2025-6-30` |
| **Monthly** | `YYYY-M` | `2024-1` (Jan), `2024-12` (Dec) |
| **Quarterly** | `YYYY-Q` | `2024-1` (Q1), `2024-4` (Q4) |
| **Annual** | `YYYY` | `2024`, `2020` |
| **Weekly** | `YYYY-W` | `2024-1` (week 1) |

BCRP's own documentation gives daily periods as `DD-MM-YYYY`, but the API answers such a
range with every value `n.d.` (checked 2026-12-24); it honours `YYYY-M-D`. The MCP tools
accept the documented `DD-MM-YYYY` and rewrite it.

**Important:** All series in a single request must have the same frequency.
If mixed frequencies are provided, only data matching the first series' frequency is returned.

## JSON Response Structure

```json
{
  "config": {
    "title": "Category title",
    "series": [
      {
        "name": "Full series name",
        "dec": "2"
      }
    ]
  },
  "periods": [
    {
      "name": "Ene.2024",
      "values": ["100.5", "n.d."]
    }
  ]
}
```

**Period label formats by frequency** (Spanish / with `language=ing`):
- Monthly: `Ene.2024`, `Dic.2025` / `Jan.2024`, `Dec.2025`
- Quarterly: `T1.24`, `T4.25` / `Q1.24`, `Q4.25`
- Daily: `01.Ene.24`, `30.Jun.26` / `01.Jan.24`, `30.Jun.26`
- Annual: `2024`

`n.d.` in values means no data (not available) for that period.

## URL Examples

```
# Single monthly series, all available data
/api/PN00196MM/json

# Two daily series, date range (YYYY-M-D; DD-MM-YYYY returns only n.d.)
/api/PD04637PD-PD12301MD/json/2024-1-1/2025-6-30/esp

# Five monthly series, year range, English
/api/PN00496MM-PN00500MM/json/2020-1/2025-12/ing

# Quarterly nominal GDP and money growth
/api/PN03503MQ-PN03501MQ/json/2020-1/2025-4/esp

# Ten monthly series (maximum)
/api/PN00001MM-PN00002MM-PN00003MM-PN00004MM-PN00005MM-PN00006MM-PN00007MM-PN00008MM-PN00009MM-PN00010MM/json
```

## POST Method

Equivalent to GET but with form-encoded body:

```
POST https://estadisticas.bcrp.gob.pe/estadisticas/series/api/
Content-Type: application/x-www-form-urlencoded

series=PN00196MM-PN00178MM&formato=json&fechaini=2024-1&fechafin=2024-12&idioma=esp
```

## Error Handling

The API answers HTTP 200 in every case below; none of them is an error status.
Observed on 2026-12-24:

- **Unknown code**: an HTML page from BCRP's CDN (Imperva), or a JSON body whose
  `config` is broken (`"config": { ] }`), e.g. for a withdrawn series.
- **The same HTML page, now and then, for a valid code**: 2 answers in 24 for
  `PN03503MQ`. Ask again before concluding the code does not exist.
- **Range with no data, reversed range, or unparseable periods**: valid JSON with
  `"periods": []`.
- **A period of the wrong frequency**: anything from that HTML page to the series'
  whole history, or a shorter range (`2024-3` on a daily code means 1 March).

The MCP tools turn these into typed errors: `[not_found]` for an unknown code (after
two quick retries), `[usage]` for a reversed or malformed range, checked before any
request is made.

## Rate Limits

BCRPData does not publish official rate limits. For respectful usage:
- Cache responses for at least 5 minutes (default in this MCP)
- Avoid parallel requests to the same series
- Use date ranges to fetch data in batches rather than period-by-period

## Finding Series Codes

BCRPData holds thousands of series; this server's catalog lists a curated few.
Browse the full catalog at: https://estadisticas.bcrp.gob.pe/estadisticas/series/
"""

PERIOD_FORMAT_GUIDE = """\
# BCRP Period Format Reference

## Quick Reference

| Frequency | Query format | Period label (in response) | Example query |
|-----------|-------------|---------------------------|---------------|
| Daily | `DD-MM-YYYY` | `01.Ene.25`, `24.Jun.26` | `01-06-2025` |
| Monthly | `YYYY-M` | `Ene.2024`, `Dic.2025` | `2024-1` |
| Quarterly | `YYYY-Q` | `T1.24`, `T4.25` (English: `Q1.24`) | `2024-3` |
| Annual | `YYYY` | `2024` | `2024` |
| Weekly | `YYYY-W` (not verified against a live weekly series) | `Sem.1.2024` | `2024-1` |

**A bare year works for daily, monthly, quarterly and annual series**: `2024` as start means its first period
(1 Jan, January or Q1) and as end its last one. That is the way to give one range to
`bcrp_get_series_long` when the codes mix frequencies.

**A period that does not fit the series' frequency is refused** with a `[usage]` error
(`2024-3` for a daily code, `01-01-2024` for a monthly one), and so is a range whose end
comes before its start. The API itself would answer these with wrong or empty data.

## Monthly Period Numbers

| Month | Number | Spanish abbreviation |
|-------|--------|---------------------|
| January | 1 | Ene |
| February | 2 | Feb |
| March | 3 | Mar |
| April | 4 | Abr |
| May | 5 | May |
| June | 6 | Jun |
| July | 7 | Jul |
| August | 8 | Ago |
| September | 9 | Sep |
| October | 10 | Oct |
| November | 11 | Nov |
| December | 12 | Dic |

## Quarterly Period Numbers

| Quarter | Number |
|---------|--------|
| Q1 (Jan–Mar) | 1 |
| Q2 (Apr–Jun) | 2 |
| Q3 (Jul–Sep) | 3 |
| Q4 (Oct–Dec) | 4 |

## Rules and Gotchas

1. **Omit periods to get latest data**: The API returns the most recent available data
   if no start/end period is specified: a trailing window of roughly 60 months for monthly
   series and ~90 observations for daily ones. It is not the series' full history; ask for
   an explicit wide range (or use `bcrp_describe_series`) to learn where a series starts.

2. **Single period = single-date query**: Providing only `start_period` without `end_period`
   returns data for that single period.

3. **Frequency constraint**: All series in one call must have the same frequency.
   The API silently drops series with mismatched frequency — no error is returned.

4. **Period zero-padding**: Do NOT zero-pad period numbers. Use `2024-1` not `2024-01`.

5. **Daily out-of-range**: If the date range has no trading days (e.g., weekend-only range),
   the periods array will be empty.

6. **Daily date separators**: Hyphens (`01-01-2025`) or slashes (`01/01/2025`) both work.

7. **Several codes come back reordered, without their codes**: a request for
   `PN00500MM-PN00178MM-PN00496MM-PN00196MM` returned the series in ascending code order,
   and the body names each series but never states its code. Do not map `values[i]` to
   the i-th code you typed. The MCP tools avoid this by requesting one code at a time.

## Period Detection from Response Labels

When the API returns data, the `name` field of each period indicates the actual frequency:
- `01.Ene.25` → daily (format: DD.Mon.YY)
- `Ene.2024` → monthly (format: Mon.YYYY)
- `T1.2024` or `T4.25` → quarterly (format: TQ.YYYY or TQ.YY; `Q1.24` in English)
- `2024` → annual
"""


def register_resources(mcp: FastMCP) -> None:

    @mcp.resource(
        "bcrp://api-guide",
        name="BCRP API Developer Guide",
        description=(
            "Complete guide for the BCRPData public API: URL structure, period formats, "
            "response schema, error handling, and URL examples for all frequencies."
        ),
        mime_type="text/markdown",
    )
    def api_guide() -> str:
        return API_GUIDE

    @mcp.resource(
        "bcrp://period-formats",
        name="BCRP Period Format Reference",
        description=(
            "Quick reference for BCRP period formats by frequency: "
            "daily (DD-MM-YYYY), monthly (YYYY-M), quarterly (YYYY-Q), annual (YYYY). "
            "Includes month/quarter number tables and common gotchas."
        ),
        mime_type="text/markdown",
    )
    def period_formats() -> str:
        return PERIOD_FORMAT_GUIDE

    @mcp.resource(
        "bcrp://series-catalog",
        name="BCRP Series Catalog",
        description=(
            "Curated catalog of important BCRP series organized by category: "
            "exchange rates, interest rates, international reserves, liquidity, "
            "credit, financial markets, commodities, and quarterly money/nominal-GDP growth. "
            "Each entry includes the series code, name, description, unit, and period format."
        ),
        mime_type="text/markdown",
    )
    def series_catalog() -> str:
        lines = [
            "# BCRP Series Catalog",
            "",
            "Curated catalog of commonly used BCRP series codes. Each name is the one the",
            "BCRPData API returns for that code (checked 2026-12-24).",
            "Use codes with `bcrp_get_series`, `bcrp_get_latest`, or `bcrp_describe_series`.",
            "",
        ]

        for category, series_list in CATALOG.items():
            category_title = category.replace("_", " ").title()
            freq = series_list[0].get("frequency", "?") if series_list else "?"
            lines.append(f"## {category_title}")
            lines.append(f"**Frequency:** {freq}  |  **Series count:** {len(series_list)}")
            lines.append("")
            lines.append("| Code | Name | Unit | Period Format |")
            lines.append("|------|------|------|---------------|")
            for s in series_list:
                lines.append(
                    f"| `{s['code']}` | {s['name']} | {s.get('unit', '—')} | "
                    f"{s.get('period_format', '—')} |"
                )
            lines.append("")
            lines.append("**Descriptions:**")
            for s in series_list:
                lines.append(f"- **{s['code']}**: {s.get('description', '')}")
            lines.append("")

        lines += [
            "---",
            "",
            "## Finding More Series",
            "",
            "BCRPData holds thousands more series than this catalog lists.",
            "Browse all series at: https://estadisticas.bcrp.gob.pe/estadisticas/series/",
            "",
            "Use `bcrp_search_catalog` to search this catalog by keyword.",
            "Use `bcrp_list_catalog_categories` to see all available categories.",
        ]

        return "\n".join(lines)
