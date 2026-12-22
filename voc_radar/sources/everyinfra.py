"""Optional extended social adapter (Xiaohongshu, Douyin, TikTok, X, YouTube) via EveryInfra."""
from __future__ import annotations

import json
import os
from typing import Any

from ..config import ExtendedSocialConfig
from ..models import SignalItem
from .http import PostFn, clean_html_text, http_post_json

EVERYINFRA_RATE_TABLE: dict[str, dict[str, Any]] = {
    "xiaohongshu": {
        "platform": "xiaohongshu",
        "action": "search",
        "param": "keyword",
        "usd_per_1k": 5.56,
        "label": "Xiaohongshu / RedNote search",
    },
    "douyin": {
        "platform": "douyin",
        "action": "search",
        "param": "keyword",
        "usd_per_1k": 8.33,
        "comments_usd_per_1k": 0.56,
        "label": "Douyin video search ($0.56/1K comments)",
    },
    "tiktok": {
        "platform": "tiktok",
        "action": "search",
        "param": "keyword",
        "usd_per_1k": 0.56,
        "label": "TikTok video search & comments",
    },
    "twitter": {
        "platform": "twitter",
        "action": "search",
        "param": "keyword",
        "usd_per_1k": 0.79,
        "label": "X / Twitter post search ($0.56/1K comments)",
    },
    "youtube": {
        "platform": "youtube",
        "action": "search",
        "param": "keyword",
        "usd_per_1k": 0.78,
        "label": "YouTube search ($0.56/1K comments & transcripts)",
    },
}


def plan_everyinfra_extended(
    ext_cfg: ExtendedSocialConfig,
    keywords: list[str],
    *,
    ref: str = "d4-mag-radar-b1",
) -> dict[str, Any]:
    """Build deterministic request plan and transparent USD cost preview without calling API."""
    platforms = [
        p.lower()
        for p in (ext_cfg.platforms or list(EVERYINFRA_RATE_TABLE.keys()))
        if p.lower() in EVERYINFRA_RATE_TABLE
    ]
    requests: list[dict[str, Any]] = []
    est_usd = 0.0
    for plat in platforms:
        spec = EVERYINFRA_RATE_TABLE[plat]
        for kw in keywords[:3]:
            cleaned = kw.replace('"', "").strip()
            if not cleaned:
                continue
            call_usd = round(float(spec["usd_per_1k"]) / 1000.0, 6)
            est_usd += call_usd
            requests.append(
                {
                    "endpoint": ext_cfg.endpoint,
                    "payload": {
                        "platform": spec["platform"],
                        "action": spec["action"],
                        "params": {spec["param"]: cleaned},
                    },
                    "estimated_usd": call_usd,
                }
            )
    return {
        "provider": "everyinfra",
        "configured": bool(ext_cfg.provider == "everyinfra"),
        "has_api_key": bool(ext_cfg.api_key or os.environ.get("EVERYINFRA_API_KEY")),
        "platforms": platforms,
        "planned_calls": len(requests),
        "estimated_total_usd": round(est_usd, 4),
        "currency": "USD",
        "get_api_key_url": f"https://everyinfra.com/app?ref={ref}&ui_locales=en",
        "docs_url": f"https://everyinfra.com/app?ref={ref}&ui_locales=en",
        "requests": requests,
    }


def fetch_everyinfra_extended(
    ext_cfg: ExtendedSocialConfig,
    keywords: list[str],
    *,
    dry_run: bool = False,
    poster: PostFn = http_post_json,
) -> tuple[list[SignalItem], list[str], dict[str, Any]]:
    """Fetch extended social mentions when provider=everyinfra and EVERYINFRA_API_KEY are set."""
    plan = plan_everyinfra_extended(ext_cfg, keywords)
    if ext_cfg.provider != "everyinfra":
        return [], [], plan
    api_key = (ext_cfg.api_key or os.environ.get("EVERYINFRA_API_KEY", "")).strip()
    if dry_run or not api_key:
        if not api_key and not dry_run:
            return (
                [],
                [
                    "social_extended(everyinfra): EVERYINFRA_API_KEY not set — skipping live extended scan "
                    "(get a pay-as-you-go key at https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en)"
                ],
                plan,
            )
        return [], [], plan

    items: list[SignalItem] = []
    errors: list[str] = []
    headers = {"Authorization": f"Bearer {api_key}"}

    for req_spec in plan["requests"]:
        payload = req_spec["payload"]
        plat = payload["platform"]
        kw = payload["params"]["keyword"]
        status, body = poster(ext_cfg.endpoint, payload, headers, 20)
        if status != 200:
            errors.append(f"everyinfra({plat}/{kw}): HTTP {status}")
            continue
        try:
            obj = json.loads(body)
        except json.JSONDecodeError as exc:
            errors.append(f"everyinfra({plat}/{kw}): invalid JSON ({exc})")
            continue

        rows = obj.get("data") if isinstance(obj.get("data"), list) else obj.get("items") or []
        if isinstance(rows, dict):
            rows = rows.get("items") or rows.get("notes") or rows.get("videos") or rows.get("tweets") or []
        for idx, row in enumerate(rows[:10]):
            if not isinstance(row, dict):
                continue
            eid = str(row.get("id") or row.get("note_id") or row.get("aweme_id") or f"{plat}-{kw}-{idx}")
            title = str(
                row.get("title")
                or clean_html_text(str(row.get("text") or row.get("desc") or row.get("content") or ""), 90)
                or f"{plat} result #{idx + 1}"
            ).strip()
            url = str(row.get("url") or row.get("share_url") or "").strip()
            snippet = clean_html_text(str(row.get("text") or row.get("desc") or row.get("content") or title))
            items.append(
                SignalItem(
                    source="everyinfra",
                    platform=plat,
                    external_id=eid,
                    title=title,
                    url=url,
                    author=str(row.get("author") or row.get("nickname") or row.get("username") or "").strip(),
                    published_at=str(row.get("published_at") or row.get("created_at") or "").strip(),
                    snippet=snippet,
                    matched_keyword=kw,
                    score=int(row.get("like_count") or row.get("likes") or 0),
                    comments_count=int(row.get("comment_count") or row.get("comments") or 0),
                    meta={"provider": "everyinfra"},
                )
            )

    return items, errors, plan
