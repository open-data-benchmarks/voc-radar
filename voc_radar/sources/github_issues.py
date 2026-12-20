"""Zero-key GitHub Issues search fetcher (optional GITHUB_TOKEN env fallback)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
import urllib.parse

from ..models import SignalItem
from .http import FetchFn, clean_html_text, http_get

GH_SEARCH_URL = "https://api.github.com/search/issues"


def _build_query(raw_query: str, cutoff_date: str) -> str:
    q = raw_query.strip()
    if "is:" not in q:
        q = f"is:issue {q}"
    if "in:" not in q:
        q = f"{q} in:title,body"
    if "updated:" not in q and "created:" not in q:
        q = f"{q} updated:>={cutoff_date}"
    return q


def fetch_github_issues(
    keywords: list[str],
    *,
    queries: list[str] | None = None,
    repos: list[str] | None = None,
    lookback_hours: int = 168,
    limit: int = 10,
    getter: FetchFn = http_get,
) -> tuple[list[SignalItem], list[str]]:
    """Query GitHub Issues Search API scoped strictly to in:title,body."""
    cutoff_date = (datetime.now(timezone.utc) - timedelta(hours=max(24, lookback_hours))).strftime(
        "%Y-%m-%d"
    )
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    headers: dict[str, str] = {"Accept": "application/vnd.github+json"}
    if tok:
        headers["Authorization"] = f"Bearer {tok}"

    search_specs: list[tuple[str, str]] = []
    for q in queries or []:
        if q.strip():
            search_specs.append((q.strip(), _build_query(q, cutoff_date)))
    if not search_specs:
        for kw in keywords[:4]:
            words = [w for w in kw.replace('"', "").split() if w]
            if not words:
                continue
            quoted = " ".join(f'"{w}"' for w in words[:3])
            search_specs.append((kw, _build_query(quoted, cutoff_date)))

    for repo in repos or []:
        r_clean = repo.strip()
        if r_clean and "/" in r_clean:
            search_specs.append((r_clean, f"is:issue repo:{r_clean} updated:>={cutoff_date}"))

    items: list[SignalItem] = []
    errors: list[str] = []
    seen_urls: set[str] = set()

    for label, final_q in search_specs[:6]:
        url = f"{GH_SEARCH_URL}?" + urllib.parse.urlencode(
            {
                "q": final_q,
                "sort": "updated",
                "order": "desc",
                "per_page": str(max(1, min(20, limit))),
            }
        )
        status, body = getter(url, headers, 12)
        if status != 200:
            errors.append(f"github_issues({label}): HTTP {status}")
            continue
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            errors.append(f"github_issues({label}): invalid JSON ({exc})")
            continue

        for issue in data.get("items") or []:
            html_url = str(issue.get("html_url") or "").strip()
            title = str(issue.get("title") or "").strip()
            if not html_url or html_url in seen_urls or not title:
                continue
            title_lc = title.lower()
            if any(
                noise in title_lc
                for noise in ("dependency dashboard", "renovate dashboard", "bump ")
            ):
                continue
            seen_urls.add(html_url)
            repo_url = str(issue.get("repository_url") or "")
            repo_name = "/".join(repo_url.rstrip("/").split("/")[-2:]) if repo_url else "github"
            user = issue.get("user") if isinstance(issue.get("user"), dict) else {}
            reactions = issue.get("reactions") if isinstance(issue.get("reactions"), dict) else {}
            items.append(
                SignalItem(
                    source="github_issues",
                    platform=f"github:{repo_name}",
                    external_id=str(issue.get("id") or html_url),
                    title=title,
                    url=html_url,
                    author=str(user.get("login") or "").strip(),
                    published_at=str(issue.get("updated_at") or issue.get("created_at") or "").strip(),
                    snippet=clean_html_text(issue.get("body") or title),
                    matched_keyword=label,
                    score=int(reactions.get("total_count") or 0),
                    comments_count=int(issue.get("comments") or 0),
                    meta={"state": str(issue.get("state") or "open"), "repo": repo_name},
                )
            )
    return items, errors
