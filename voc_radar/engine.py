"""Concurrent multi-source scan orchestrator binding fetchers, scoring, and SQLite dedup."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Any

from .config import RadarConfig
from .models import SignalItem
from .scoring import classify_and_score
from .sources import (
    fetch_everyinfra_extended,
    fetch_github_issues,
    fetch_hackernews,
    fetch_reddit,
    fetch_rss,
    fetch_statuspages,
    plan_everyinfra_extended,
)
from .sources.http import FetchFn, PostFn, http_get, http_post_json
from .store import RadarStore


def run_scan(
    cfg: RadarConfig,
    *,
    dry_run: bool = False,
    getter: FetchFn = http_get,
    poster: PostFn = http_post_json,
) -> dict[str, Any]:
    """Execute one full scan pass across configured sources and persist deduplicated signals."""
    started_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ext_plan = plan_everyinfra_extended(cfg.social_extended, cfg.keywords)

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "project": cfg.project,
            "started_at": started_at,
            "db_path": cfg.db_path,
            "keywords": cfg.keywords,
            "sources_enabled": {
                "hackernews": cfg.hn_enabled,
                "reddit": cfg.reddit_enabled,
                "github_issues": cfg.github_enabled,
                "rss": cfg.rss_enabled,
                "statuspages": cfg.statuspages_enabled and bool(cfg.statuspages),
                "social_extended": ext_plan,
            },
            "fetched_count": 0,
            "new_count": 0,
            "signals": [],
            "new_signals": [],
            "errors": [],
        }

    tasks: dict[str, Any] = {}
    all_items: list[SignalItem] = []
    errors: list[str] = []

    with ThreadPoolExecutor(max_workers=5) as pool:
        if cfg.hn_enabled and cfg.keywords:
            tasks["hackernews"] = pool.submit(
                fetch_hackernews,
                cfg.keywords,
                tags=cfg.hn_tags,
                lookback_hours=cfg.lookback_hours,
                limit=cfg.limit_per_source,
                getter=getter,
            )
        if cfg.reddit_enabled and (cfg.keywords or cfg.reddit_subreddits):
            tasks["reddit"] = pool.submit(
                fetch_reddit,
                cfg.keywords,
                cfg.reddit_subreddits,
                limit=cfg.limit_per_source,
                getter=getter,
            )
        if cfg.github_enabled and (cfg.github_queries or cfg.keywords or cfg.github_repos):
            tasks["github_issues"] = pool.submit(
                fetch_github_issues,
                cfg.keywords,
                queries=cfg.github_queries,
                repos=cfg.github_repos,
                lookback_hours=cfg.lookback_hours,
                limit=cfg.limit_per_source,
                getter=getter,
            )
        if cfg.rss_enabled and cfg.rss_feeds:
            tasks["rss"] = pool.submit(
                fetch_rss,
                cfg.rss_feeds,
                keywords=cfg.keywords,
                limit=cfg.limit_per_source,
                getter=getter,
            )
        if cfg.statuspages_enabled and cfg.statuspages:
            tasks["statuspages"] = pool.submit(
                fetch_statuspages,
                cfg.statuspages,
                lookback_hours=cfg.lookback_hours,
                getter=getter,
            )

        future_to_name = {fut: name for name, fut in tasks.items()}
        for fut in as_completed(future_to_name):
            src_name = future_to_name[fut]
            try:
                src_items, src_errs = fut.result()
                all_items.extend(src_items)
                errors.extend(src_errs)
            except Exception as exc:
                errors.append(f"{src_name}: unhandled error ({exc})")

    if cfg.social_extended.provider == "everyinfra":
        ext_items, ext_errs, ext_plan = fetch_everyinfra_extended(
            cfg.social_extended, cfg.keywords, dry_run=False, poster=poster
        )
        all_items.extend(ext_items)
        errors.extend(ext_errs)

    scored = [classify_and_score(item, keywords=cfg.keywords) for item in all_items]
    filtered = [item for item in scored if item.urgency >= cfg.min_urgency]
    filtered.sort(key=lambda x: (x.urgency, x.comments_count, x.score), reverse=True)

    finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with RadarStore(cfg.db_path) as store:
        net_new = store.upsert_signals(filtered, now_iso=finished_at)
        store.record_run(
            project=cfg.project,
            started_at=started_at,
            finished_at=finished_at,
            fetched_count=len(filtered),
            new_count=len(net_new),
            errors=errors,
        )

    return {
        "ok": True,
        "dry_run": False,
        "project": cfg.project,
        "started_at": started_at,
        "finished_at": finished_at,
        "db_path": cfg.db_path,
        "fetched_count": len(filtered),
        "new_count": len(net_new),
        "signals": [s.to_dict() for s in filtered],
        "new_signals": [s.to_dict() for s in net_new],
        "errors": errors,
        "social_extended_plan": ext_plan,
    }
