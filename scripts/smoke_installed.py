"""Smoke test of an *installed* bcrp-mcp, the way a user gets it.

Run it with the interpreter of a clean virtualenv where only the built wheel
was installed, from a directory outside the repository, and with ``-I`` so the
source tree can never shadow the installed package:

    /path/to/venv/bin/python -I scripts/smoke_installed.py

It needs no network: every check uses the offline catalog. It verifies the
package metadata the MCP registry reads from PyPI, both console scripts, and a
real MCP handshake over stdio against the ``bcrp-mcp`` executable.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
from importlib.metadata import metadata, version
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PACKAGE = "bcrp-mcp"
MCP_NAME = "io.github.JOSETRA44/bcrp-mcp"
EXPECTED_TOOLS = {
    "bcrp_get_series",
    "bcrp_get_latest",
    "bcrp_get_series_long",
    "bcrp_describe_series",
    "bcrp_search_catalog",
    "bcrp_list_catalog_categories",
    "bcrp_get_macro_snapshot",
}


def check(condition: bool, message: str) -> None:
    if not condition:
        print(f"FAIL: {message}", file=sys.stderr)
        sys.exit(1)
    print(f"ok   {message}")


def executable(name: str) -> str:
    # Console scripts live next to the interpreter in a virtualenv.
    # Windows installs console scripts as <name>.exe next to the interpreter.
    candidates = [Path(sys.executable).parent / name, Path(sys.executable).parent / f"{name}.exe"]
    local = next((c for c in candidates if c.exists()), None)
    found = str(local) if local is not None else shutil.which(name)
    check(found is not None, f"`{name}` executable is installed")
    return str(found)


def run(*argv: str) -> str:
    result = subprocess.run(
        argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False
    )
    check(result.returncode == 0, f"`{' '.join(argv[1:]) or argv[0]}` exits 0 ({result.stderr.strip()[-300:]})")
    return result.stdout


async def mcp_handshake(server: str) -> None:
    params = StdioServerParameters(command=server, args=[], env=dict(os.environ))
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        init = await session.initialize()
        check(init.serverInfo.name == "BCRP Economic Data", f"serverInfo.name ({init.serverInfo.name})")
        tools = {t.name for t in (await session.list_tools()).tools}
        check(tools == EXPECTED_TOOLS, f"7 MCP tools advertised ({sorted(tools)})")
        result = await session.call_tool("bcrp_search_catalog", {"query": "tipo de cambio"})
        payload = json.loads(result.content[0].text)
        codes = {r["code"] for r in payload.get("results", [])}
        check(not result.isError and "PD04637PD" in codes, "bcrp_search_catalog finds PD04637PD over stdio")


def main() -> None:
    import bcrp_mcp

    location = Path(bcrp_mcp.__file__).resolve()
    check("site-packages" in location.parts, f"bcrp_mcp imported from the installed wheel ({location})")

    pkg_version = version(PACKAGE)
    check(bcrp_mcp.__version__ == pkg_version, f"__version__ == distribution version ({pkg_version})")
    description = metadata(PACKAGE).get("Description") or ""
    check(f"mcp-name: {MCP_NAME}" in description, "PyPI long description carries the mcp-name marker")

    bcrp = executable("bcrp")
    server = executable("bcrp-mcp")
    check(run(bcrp, "--version").strip() == f"bcrp {pkg_version}", "`bcrp --version` reports the package version")
    check(run(server, "--version").strip() == f"bcrp-mcp {pkg_version}", "`bcrp-mcp --version` reports the package version")

    out = json.loads(run(bcrp, "catalog", "search", "tipo de cambio", "-f", "json"))
    codes = {r["code"] for r in out["data"]["results"]}
    check(out["ok"] is True and "PD04637PD" in codes, "`bcrp catalog search` returns PD04637PD")

    asyncio.run(mcp_handshake(server))
    print("smoke test passed")


if __name__ == "__main__":
    main()
