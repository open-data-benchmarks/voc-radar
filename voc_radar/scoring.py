"""Deterministic zero-LLM pain classification and urgency scoring."""
from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Iterable

from .models import SignalItem

CATEGORY_PATTERNS: tuple[tuple[str, int, re.Pattern[str]], ...] = (
    (
        "outage",
        40,
        re.compile(
            r"\b(outage|down|partial outage|major outage|service disruption|unavailable|"
            r"extended maintenance|degraded|502|503|504|529|5xx|incident|postmortem)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "rate_limit",
        32,
        re.compile(
            r"\b(rate[\s-]*limit(?:ed|ing)?|too many requests|429|quota exceeded|"
            r"throttl(?:ed|ing)|backoff|403 blocked|ip blocked|401 unauthorized)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "pricing_hike",
        30,
        re.compile(
            r"\b(price hike|pricing change|pricing hike|credit multiplier|too expensive|overpriced|billing spike|"
            r"unexpected bill|deprecated|sunset(?:ting|s)?|shutting down|end of life|eol)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "migration_intent",
        28,
        re.compile(
            r"\b(alternative to|alternatives? for|migrate from|migrating from|"
            r"switch(?:ed|ing)? from|replace\b|drop-in replacement|anyone leaving)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "bug_error",
        22,
        re.compile(
            r"\b(timeout|timed out|broken|crash(?:ing|ed)?|exception|failing|failure|"
            r"404 not found|410(?: gone)?|endpoint[_ ]removed|bug|regression|connection reset)\b",
            re.IGNORECASE,
        ),
    ),
)


def parse_iso_datetime(value: str) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def classify_and_score(
    item: SignalItem,
    *,
    keywords: Iterable[str] = (),
    now: datetime | None = None,
) -> SignalItem:
    """Annotate category, matched pain tags, and 0-100 urgency score in place."""
    text = f"{item.title}\n{item.snippet}".strip()
    hits: list[str] = []
    primary_category = item.category if item.category and item.category != "mention" else "mention"
    base_weight = 15

    for category, weight, pattern in CATEGORY_PATTERNS:
        m = pattern.findall(text)
        if m:
            if primary_category == "mention" or weight > base_weight:
                primary_category = category
                base_weight = weight
            for token in m:
                tok = str(token).lower().strip()
                if tok and tok not in hits:
                    hits.append(tok)

    # Boost if Statuspage active/unresolved incident meta is present
    status_val = str(item.meta.get("status", "")).lower()
    impact_val = str(item.meta.get("impact", "")).lower()
    if item.source == "statuspage":
        if impact_val in ("critical", "major"):
            base_weight = max(base_weight, 55)
        elif impact_val == "minor":
            base_weight = max(base_weight, 40)
        if status_val and status_val not in ("resolved", "postmortem", "operational"):
            base_weight += 18
            if "active_incident" not in hits:
                hits.append("active_incident")

    # Keyword match boost
    kw_hits = 0
    lower_text = text.lower()
    for kw in keywords:
        cleaned = kw.replace('"', "").strip().lower()
        if cleaned and all(part in lower_text for part in cleaned.split() if len(part) >= 2):
            kw_hits += 1
            if not item.matched_keyword:
                item.matched_keyword = kw
    kw_bonus = min(15, kw_hits * 7)

    # Engagement boost (logarithmic-like buckets without math clutter)
    eng_bonus = 0
    if item.comments_count >= 50 or item.score >= 100:
        eng_bonus = 18
    elif item.comments_count >= 15 or item.score >= 25:
        eng_bonus = 12
    elif item.comments_count >= 3 or item.score >= 5:
        eng_bonus = 6

    # Recency boost within 24h / 72h
    recency_bonus = 0
    pub_dt = parse_iso_datetime(item.published_at)
    if pub_dt is not None:
        ref_now = now or datetime.now(timezone.utc)
        age_hours = max(0.0, (ref_now - pub_dt).total_seconds() / 3600.0)
        if age_hours <= 6:
            recency_bonus = 16
        elif age_hours <= 24:
            recency_bonus = 12
        elif age_hours <= 72:
            recency_bonus = 6

    item.category = primary_category
    item.signals = hits[:8]
    item.urgency = max(5, min(100, base_weight + kw_bonus + eng_bonus + recency_bonus))
    item.ensure_fingerprint()
    return item
