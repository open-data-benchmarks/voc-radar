"""Zero-key Hacker News Algolia fetcher."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import urllib.parse

from ..models import SignalItem
from .http import FetchFn, clean_html_text, http_get

ALGOLIA_ENDPOINT = "https://hn.algolia.com/api/v1/search_by_date"


def fetch_hackernews(
    keywords: list[str],
    *,
    tags: list[str] | None = None,
    lookback_hours: int = 72,
    limit: int = 10,
    getter: FetchFn = http_get,
) -> tuple[list[SignalItem], list[str]]:
    """Query HN Algolia public API for matching stories/Ask HN/Show HN/comments."""
    if not keywords:
        return [], []
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(hours=max(1, lookback_hours))).timestamp())
    tag_expr = f"({','.join(tags or ['story', 'ask_hn', 'show_hn'])})"
    items: list[SignalItem] = []
    errors: list[str] = []

    for kw in keywords:
        cleaned_kw = kw.replace('"', "").strip()
        if not cleaned_kw:
            continue
        params = urllib.parse.urlencode(
            {
                "query": cleaned_kw,
                "tags": tag_expr,
                "numericFilters": f"created_at_i>{cutoff_ts}",
                "hitsPerPage": str(max(1, min(30, limit))),
            }
        )
        status, body = getter(f"{ALGOLIA_ENDPOINT}?{params}", None, 12)
        if status != 200:
            errors.append(f"hackernews({cleaned_kw}): HTTP {status}")
            continue
        try:
            payload = json.loads(body)
        except json.JSONDecodeError as exc:
            errors.append(f"hackernews({cleaned_kw}): invalid JSON ({exc})")
            continue

        for hit in payload.get("hits") or []:
            object_id = str(hit.get("objectID") or "").strip()
            if not object_id:
                continue
            hn_url = f"https://news.ycombinator.com/item?id={object_id}"
            title = str(
                hit.get("title")
                or hit.get("story_title")
                or clean_html_text(hit.get("comment_text") or "", 90)
                or f"HN #{object_id}"
            ).strip()
            snippet = clean_html_text(
                hit.get("comment_text") or hit.get("story_text") or hit.get("url") or title
            )
            items.append(
                SignalItem(
                    source="hackernews",
                    platform="hackernews",
                    external_id=object_id,
                    title=title,
                    url=hn_url,
                    author=str(hit.get("author") or "").strip(),
                    published_at=str(hit.get("created_at") or "").strip(),
                    snippet=snippet,
                    matched_keyword=kw,
                    score=int(hit.get("points") or 0),
                    comments_count=int(hit.get("num_comments") or 0),
                    meta={"external_link": str(hit.get("url") or "")},
                )
            )
    return items, errors
