"""HTTP client construction, including proxy configuration from the environment.

Why this module exists: httpx (checked with 0.28 and 0.29) reads ``NO_PROXY``
itself and crashes with ``httpx.InvalidURL: Invalid port`` when an entry is a
bracketed IPv6 literal such as ``[::1]``. curl and Python's ``urllib`` both
accept that spelling, and container or sandboxed agent environments (which is
where MCP servers usually run) set it routinely. With httpx's own handling,
both the ``bcrp`` CLI and the ``bcrp-mcp`` server died on startup in such an
environment before making a single request.

So the environment is read here instead: the same rules httpx applies, plus
bracket stripping for IPv6 literals. An entry that still cannot be expressed
as an httpx URL pattern is skipped with a warning, so one odd entry never
takes the whole client down. An invalid *proxy* URL, by contrast, is a real
misconfiguration and surfaces as a typed :class:`BCRPConfigError`.
"""

from __future__ import annotations

import ipaddress
import logging
import urllib.request
from http.cookiejar import CookieJar, DefaultCookiePolicy

import httpx

from .exceptions import BCRPConfigError

logger = logging.getLogger(__name__)

_PROXY_SCHEMES = ("http", "https", "all")


def _is_ip(text: str, version: int) -> bool:
    try:
        address = ipaddress.ip_address(text.split("/")[0])
    except ValueError:
        return False
    return address.version == version


def no_proxy_pattern(entry: str) -> str | None:
    """httpx mount pattern for one ``NO_PROXY`` entry, or ``None`` if blank.

    Mirrors httpx's own rules (curl semantics) and additionally accepts the
    bracketed IPv6 spelling ``[::1]``.
    """
    host = entry.strip()
    if not host:
        return None
    if "://" in host:
        return host
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    if _is_ip(host, 4):
        return f"all://{host}"
    if _is_ip(host, 6):
        return f"all://[{host}]"
    if host.lower() == "localhost":
        return f"all://{host}"
    return f"all://*{host}"


def proxy_mounts_from_env() -> dict[str, httpx.AsyncBaseTransport | None]:
    """Build the ``mounts`` mapping httpx would derive from the environment.

    ``None`` values mean "connect directly"; transport values route through a
    proxy. An empty mapping means no proxy at all.
    """
    proxies = urllib.request.getproxies()
    no_proxy = [h.strip() for h in proxies.get("no", "").split(",")]
    if "*" in no_proxy:
        return {}

    mounts: dict[str, httpx.AsyncBaseTransport | None] = {}
    for scheme in _PROXY_SCHEMES:
        url = proxies.get(scheme)
        if not url:
            continue
        if "://" not in url:
            url = f"http://{url}"
        try:
            mounts[f"{scheme}://"] = httpx.AsyncHTTPTransport(proxy=url)
        except (httpx.InvalidURL, ValueError) as exc:
            raise BCRPConfigError(
                f"The {scheme.upper()}_PROXY environment variable is not a valid proxy URL: {exc}",
                hint="Fix or unset the HTTP_PROXY / HTTPS_PROXY / ALL_PROXY environment variables.",
            ) from exc

    for entry in no_proxy:
        pattern = no_proxy_pattern(entry)
        if pattern is None:
            continue
        try:
            httpx.URL(pattern)
        except httpx.InvalidURL:
            logger.warning("Ignoring NO_PROXY entry httpx cannot parse: %r", entry)
            continue
        mounts[pattern] = None
    return mounts


def stateless_cookie_jar() -> CookieJar:
    """A cookie jar that refuses every cookie.

    BCRPData is a public, stateless API, but its CDN (Imperva) sets session
    cookies on every answer, and httpx would send them back on the next
    request. Nothing needs them: the API answers identically without. And some
    TLS-intercepting egress proxies hang on any request that carries a Cookie
    header (seen on 2026-12-24: the first request of a session answered, every
    later one timed out), so a stored cookie turned every second tool call into
    a timeout.
    """
    return CookieJar(policy=DefaultCookiePolicy(allowed_domains=[]))


def build_async_client(
    *, timeout: float, headers: dict[str, str]
) -> httpx.AsyncClient:
    """The ``httpx.AsyncClient`` every BCRP request goes through.

    Passing an explicit ``transport`` stops httpx from parsing proxy variables
    itself; ``trust_env`` stays on, so ``SSL_CERT_FILE``/``SSL_CERT_DIR`` keep
    working exactly as before. Cookies are never stored: see
    :func:`stateless_cookie_jar`.
    """
    return httpx.AsyncClient(
        timeout=httpx.Timeout(timeout),
        headers=headers,
        cookies=stateless_cookie_jar(),
        follow_redirects=True,
        transport=httpx.AsyncHTTPTransport(),
        mounts=proxy_mounts_from_env(),
    )
