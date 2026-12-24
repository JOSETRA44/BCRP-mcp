"""Proxy handling when the HTTP client is built from the environment.

Regression: with ``NO_PROXY`` containing a bracketed IPv6 literal (``[::1]``,
common in containers and agent sandboxes), httpx raised ``InvalidURL`` while
constructing the client, so ``bcrp`` and ``bcrp-mcp`` crashed before sending
a request. See ``bcrp_mcp/http_client.py``.
"""

from __future__ import annotations

import httpx
import pytest

from bcrp_mcp.client import BCRPClient
from bcrp_mcp.config import BCRPSettings
from bcrp_mcp.exceptions import BCRPConfigError, exit_code_for
from bcrp_mcp.http_client import build_async_client, no_proxy_pattern, proxy_mounts_from_env

PROXY_VARS = (
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
    "http_proxy", "https_proxy", "all_proxy", "no_proxy",
)


@pytest.fixture
def proxy_env(monkeypatch: pytest.MonkeyPatch):
    """Start from a proxy-free environment, then set what the test asks for."""
    for name in PROXY_VARS:
        monkeypatch.delenv(name, raising=False)

    def _set(**values: str) -> None:
        for name, value in values.items():
            monkeypatch.setenv(name.upper(), value)
            monkeypatch.setenv(name.lower(), value)

    return _set


class TestNoProxyPattern:
    @pytest.mark.parametrize(
        ("entry", "pattern"),
        [
            ("[::1]", "all://[::1]"),
            ("::1", "all://[::1]"),
            ("[fd8b:4f84:7d32:99::1]", "all://[fd8b:4f84:7d32:99::1]"),
            ("127.0.0.1", "all://127.0.0.1"),
            ("localhost", "all://localhost"),
            (".example.com", "all://*.example.com"),
            ("example.com", "all://*example.com"),
            ("http://internal", "http://internal"),
            ("  ", None),
        ],
    )
    def test_patterns(self, entry: str, pattern: str | None) -> None:
        assert no_proxy_pattern(entry) == pattern


class TestProxyMounts:
    def test_no_proxy_configured_means_no_mounts(self, proxy_env) -> None:
        assert proxy_mounts_from_env() == {}

    def test_bracketed_ipv6_no_proxy_is_accepted(self, proxy_env) -> None:
        proxy_env(https_proxy="http://proxy.local:3128", no_proxy="localhost,[::1],::1")
        mounts = proxy_mounts_from_env()
        assert isinstance(mounts["https://"], httpx.AsyncHTTPTransport)
        assert mounts["all://[::1]"] is None
        assert mounts["all://localhost"] is None

    def test_wildcard_disables_every_proxy(self, proxy_env) -> None:
        proxy_env(https_proxy="http://proxy.local:3128", no_proxy="*")
        assert proxy_mounts_from_env() == {}

    def test_unparseable_entry_is_skipped_not_fatal(self, proxy_env) -> None:
        proxy_env(https_proxy="http://proxy.local:3128", no_proxy="[::1]:8080,localhost")
        mounts = proxy_mounts_from_env()
        assert "all://localhost" in mounts
        assert not any("8080" in key for key in mounts)

    def test_invalid_proxy_url_is_a_typed_config_error(self, proxy_env) -> None:
        proxy_env(https_proxy="http://proxy.local:notaport")
        with pytest.raises(BCRPConfigError) as info:
            proxy_mounts_from_env()
        assert exit_code_for(info.value) == 4


async def test_client_starts_with_bracketed_ipv6_no_proxy(proxy_env) -> None:
    """End-to-end on the real constructor: fails on plain httpx env parsing."""
    proxy_env(https_proxy="http://proxy.local:3128", no_proxy="localhost,[::1]")
    async with BCRPClient(BCRPSettings()) as client:
        assert client._http is not None


async def test_requests_go_through_the_configured_proxy(proxy_env) -> None:
    proxy_env(https_proxy="http://proxy.local:3128", no_proxy="[::1]")
    mounts = proxy_mounts_from_env()
    http = httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(), mounts=mounts)
    try:
        bcrp = http._transport_for_url(httpx.URL("https://estadisticas.bcrp.gob.pe/x"))
        local = http._transport_for_url(httpx.URL("http://[::1]:8000/"))
        assert bcrp is mounts["https://"]
        assert local is http._transport
    finally:
        await http.aclose()


async def test_cookies_the_cdn_sets_are_never_sent_back(monkeypatch: pytest.MonkeyPatch) -> None:
    """BCRP's CDN (Imperva) sets session cookies on every answer.

    Some TLS-intercepting egress proxies hang on any request carrying a Cookie
    header, which turned every second tool call of a session into a timeout
    (seen live on 2026-12-24). The API answers the same without cookies.
    """
    seen: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers.get("cookie"))
        return httpx.Response(
            200,
            json={"config": {"title": "t", "series": [{"name": "n", "dec": "2"}]}, "periods": []},
            headers={"set-cookie": "visid_incap_3341028=abc; path=/; Domain=.bcrp.gob.pe"},
        )

    for var in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(var, raising=False)
    client = build_async_client(timeout=5, headers={})
    client._transport = httpx.MockTransport(handler)
    async with client:
        await client.get("https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PD04637PD/json")
        await client.get("https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PD04638PD/json")
    assert seen == [None, None]
