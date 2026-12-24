# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- 16 of the 35 catalog entries described a different series or unit than the
  code returns (and 2 more were imprecise), checked against the live API on
  2026-12-24. Among them: `PN00190MM`
  was sold as liquidity in soles and is liquidity in dollars (millions US$);
  `PD04721XD` as the Dow Jones index and is its daily % change; `PD04703XD`
  (zinc) in US$ per tonne and is US cents per pound; `PN03502MQ`, `PN03504MQ`
  and `PN03505MQ` under each other's names. Every catalog name is now the name
  BCRP gives the code, with units read off it, and a test holds them to a
  recorded API answer (plus a live check). The gold price `PD04706XD` no longer
  answers with data and was replaced by `PD04704XD` (LBMA). The quarterly
  category is now `money_and_gdp_quarterly` (filtering by `gdp_quarterly` still
  matches it). Prompts, snapshot description and skill follow.
- A period that does not fit the series' frequency, or a reversed range, was
  sent to BCRP, which answers with an empty series, the HTML "unknown code"
  page, the whole history, or a shorter range (`2024-3` on a daily code meant
  1 March). It is now refused with a `[usage]` error before any request. A bare
  year now works at every frequency, which gives `bcrp_get_series_long` a range
  that fits mixed frequencies.
- BCRP's CDN sometimes answers a valid code with the HTML page it uses for
  unknown ones (2 answers in 24 on 2026-12-24); that was reported as "not
  found". An HTML answer is now asked again twice, briefly, first. A body with
  no series metadata (`"config": { ] }`, sent for withdrawn codes) is now
  "not found" instead of "unexpected response".
- `bcrp_get_series_long` dropped codes that returned nothing without saying
  so; they are now listed in `skipped`, with the reason, plus a `warning`.
- MCP tool errors now start with their code (`[not_found]`, `[usage]`,
  `[network]`, `[rate_limit]`, `[api]`).
- English answers (`language="ing"`) label quarters `Q1.24`; they were
  reported as monthly, with `date: null` in the long export.
- `bcrp_get_latest` with more periods than BCRP's recent window (20 quarters,
  10 years) returned fewer than asked; it now reads the full history.
- The client no longer stores the cookies BCRP's CDN sets. Behind a
  TLS-intercepting proxy that hangs on any Cookie header, every request after
  the first one of a session timed out.
- The API guide resource gave a daily URL example (`01-01-2024/...`) that the
  API answers with only `n.d.`, and described error cases that do not match
  what the API returns. Unbacked series counts ("8,000+ monthly ...") and the
  M1/M2 labels were removed. Two CLI help examples were wrong (one mixed
  frequencies and failed; one called a discontinued CPI series `pbi.csv`).

## [0.1.1] - 2026-12-17

### Fixed

- Several codes in one call (`bcrp_get_series`, `bcrp_get_latest`, the monthly
  part of `bcrp_get_macro_snapshot`, and the CLI equivalents) could show values
  under the wrong code. The BCRP API reorders series in a multi-code request and
  never states which code each one is; codes were assigned by request position.
  Each code is now fetched on its own and the results are merged by period.
- `bcrp_describe_series` / `bcrp series describe` reported BCRP's trailing
  window (the last ~60 months or ~90 days) as the "available range". They now
  request each series' whole history and report its real first and last period
  with data, plus how many periods carry a value, per series.
- Catalog search ignored queries typed without accents (`credito` found
  nothing, although the tool description suggests it) and matched on any single
  word, so `tipo de cambio` returned 34 of the 35 catalogued series. Matching now ignores
  accents and requires every meaningful word.
- Catalog labels for `PN00496MM` (credit in soles only, not total credit) and
  `PN00500MM` (monthly % change of credit in dollars, not 12-month credit
  growth), as named by the API itself; the snapshot, prompts and skill follow.
- The weekly live API check could not run: it built `BCRPClient()` without
  settings, a `TypeError`. Settings are now optional, and the check also covers
  the two fixes above against the real API.
- A PHP notice that BCRP may append after a complete JSON body no longer turns a
  good response into an "unexpected response format" error.
- The server announced the `mcp` SDK's version in `serverInfo`; it now reports
  its own.

### Changed

- `bcrp_get_series` and `bcrp_get_latest` refuse codes of different
  frequencies with a usage error pointing to `bcrp_get_series_long`, instead of
  passing them to the API.

## [0.1.0] - 2026-08-22

### Added

- Conformance with [`ARSENAL-SPEC.md`](../ARSENAL-SPEC.md), the CLI contract shared
  by every research server in this workspace:
  - Five output formats: `table`, `json`, `jsonl`, `csv`, `md`.
  - A stable JSON envelope (`ok`, `command`, `source`, `fetched_at`, `cached`,
    `count`, `meta`, `data`, `rows`) and a matching error envelope carrying an
    actionable `hint`.
  - Seven documented exit codes, so a script can branch on *why* a call failed.
  - A disk cache shared across invocations, with `--refresh`, `--no-cache` and a
    `cache stats|clear|path` subcommand.
  - `describe --json`: a machine-readable manifest derived from the parser
    itself, so it cannot drift from the real commands.
  - UTF-8 output forced on Windows consoles, which default to a code page that
    cannot encode accented text.
- A curated catalog so you can find a series code by keyword.
- Multi-series export in tidy long format (series_code, period, value).
- `server.json` for the official MCP registry, plus `LICENSE`, `SECURITY.md` and
  `CONTRIBUTING.md`.

### Changed

- Data goes to stdout and notes to stderr, so piping to `jq` always yields
  parseable output.

[0.1.1]: https://github.com/JOSETRA44/bcrp-mcp/releases/tag/v0.1.1
[0.1.0]: https://github.com/JOSETRA44/bcrp-mcp/releases/tag/v0.1.0
