from __future__ import annotations

from urllib.parse import urlparse


LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def is_local_hostname(hostname: str | None) -> bool:
    if not hostname:
        return False
    lowered = hostname.lower()
    if lowered in LOCAL_HOSTS:
        return True
    if "." not in lowered:
        return True
    return False


def validate_target_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("target_url must use http or https")
    if not parsed.netloc:
        raise ValueError("target_url must include a host")
    if parsed.scheme == "http" and not is_local_hostname(parsed.hostname):
        raise ValueError("non-local targets must use https")
    return value

