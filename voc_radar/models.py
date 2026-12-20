"""Core signal models and canonical deduplication helpers."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "fbclid",
    "gclid",
}


def canonicalize_url(raw_url: str) -> str:
    """Normalize URL scheme/host and drop noisy tracking query parameters."""
    text = str(raw_url or "").strip()
    if not text:
        return ""
    parsed = urlparse(text)
    if not parsed.scheme or not parsed.netloc:
        return text
    cleaned_qs = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in TRACKING_PARAMS
    ]
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/") or "/"
    return urlunparse((parsed.scheme.lower(), netloc, path, "", urlencode(cleaned_qs), ""))


def make_fingerprint(source: str, external_id: str, url: str, title: str = "") -> str:
    """Build deterministic 24-char SHA-256 fingerprint for SQLite deduplication."""
    canon = canonicalize_url(url)
    key = f"{source.strip().lower()}|{external_id.strip() or canon}|{title.strip().lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


@dataclass(slots=True)
class SignalItem:
    """Normalized VoC / error / outage item emitted by every source adapter."""

    source: str
    platform: str
    external_id: str
    title: str
    url: str
    author: str = ""
    published_at: str = ""
    snippet: str = ""
    matched_keyword: str = ""
    score: int = 0
    comments_count: int = 0
    category: str = "mention"
    urgency: int = 20
    signals: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
    fingerprint: str = ""

    def ensure_fingerprint(self) -> "SignalItem":
        if not self.fingerprint:
            self.fingerprint = make_fingerprint(
                self.source, self.external_id, self.url, self.title
            )
        return self

    def to_dict(self) -> dict[str, Any]:
        self.ensure_fingerprint()
        return asdict(self)
