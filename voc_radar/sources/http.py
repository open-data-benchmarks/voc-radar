"""Lightweight stdlib HTTP helpers with gzip decoding and typed FetchFn."""
from __future__ import annotations

import gzip
import html
import json
import re
from typing import Any, Callable
import urllib.error
import urllib.request

DEFAULT_UA = "python:voc-radar:v0.1.0 (https://github.com/open-data-benchmarks/voc-radar)"
FetchFn = Callable[[str, dict[str, str] | None, int], tuple[int, str]]
PostFn = Callable[[str, dict[str, Any], dict[str, str] | None, int], tuple[int, str]]

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def clean_html_text(raw: str, max_len: int = 280) -> str:
    """Strip HTML tags and collapse whitespace into a clean snippet."""
    if not raw:
        return ""
    unescaped = html.unescape(str(raw))
    no_tags = _TAG_RE.sub(" ", unescaped)
    collapsed = _WS_RE.sub(" ", no_tags).strip()
    if len(collapsed) > max_len:
        return collapsed[: max_len - 1].rstrip() + "…"
    return collapsed


def http_get(
    url: str,
    headers: dict[str, str] | None = None,
    timeout: int = 12,
) -> tuple[int, str]:
    """Perform HTTP GET returning (status_code, text_body) without raising on 4xx/5xx."""
    hdrs = {
        "User-Agent": DEFAULT_UA,
        "Accept-Encoding": "gzip",
        "Accept": "application/json, application/atom+xml, application/rss+xml, text/xml;q=0.9, */*;q=0.8",
        **(headers or {}),
    }
    req = urllib.request.Request(url, headers=hdrs, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            return resp.status, raw.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = str(exc)
        return exc.code, body
    except Exception as exc:
        return 0, str(exc)


def http_post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
    timeout: int = 15,
) -> tuple[int, str]:
    """POST JSON payload and return (status_code, text_body)."""
    hdrs = {
        "User-Agent": DEFAULT_UA,
        "Content-Type": "application/json",
        **(headers or {}),
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=hdrs, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = str(exc)
        return exc.code, body
    except Exception as exc:
        return 0, str(exc)
