"""Zero-key Reddit fetcher with fast concurrent RSS & Arctic Shift mirror fallback."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import urllib.parse
import xml.etree.ElementTree as ET

from ..models import SignalItem
from .http import FetchFn, clean_html_text, http_get

REDDIT_JSON_HEADERS = {"User-Agent": "python:voc-radar:v0.1.0 (by /u/vocradar_oss)"}
ARCTIC_ENDPOINT = "https://arctic-shift.photon-reddit.com/api/posts/search"
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


def _from_utc_ts(ts: object) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return ""


def _match_keyword(title: str, snippet: str, keywords: list[str]) -> str:
    txt = f"{title}\n{snippet}".lower()
    for kw in keywords:
        toks = [t for t in kw.replace('"', "").lower().split() if len(t) >= 2]
        if toks and all(t in txt for t in toks):
            return kw
    return ""


def _parse_reddit_listing(raw_json: str, kw: str, fallback_sub: str = "") -> list[SignalItem]:
    data = json.loads(raw_json)
    children = (data.get("data") or {}).get("children") or []
    out: list[SignalItem] = []
    for child in children:
        post = child.get("data") if isinstance(child, dict) else None
        if not isinstance(post, dict):
            continue
        post_id = str(post.get("id") or "").strip()
        permalink = str(post.get("permalink") or "").strip()
        url = (
            f"https://www.reddit.com{permalink}"
            if permalink.startswith("/")
            else str(post.get("url") or "")
        )
        title = str(post.get("title") or "").strip()
        if not post_id or not title:
            continue
        sub = str(post.get("subreddit") or fallback_sub).strip()
        out.append(
            SignalItem(
                source="reddit",
                platform=f"reddit/r/{sub}" if sub else "reddit",
                external_id=post_id,
                title=title,
                url=url,
                author=str(post.get("author") or "").strip(),
                published_at=_from_utc_ts(post.get("created_utc")),
                snippet=clean_html_text(post.get("selftext") or title),
                matched_keyword=kw,
                score=int(post.get("score") or 0),
                comments_count=int(post.get("num_comments") or 0),
                meta={"subreddit": sub, "transport": "reddit_json"},
            )
        )
    return out


def _parse_reddit_rss(raw_xml: str, sub: str, keywords: list[str]) -> list[SignalItem]:
    root = ET.fromstring(raw_xml)
    out: list[SignalItem] = []
    for entry in root.findall("atom:entry", ATOM_NS):
        entry_id = (entry.findtext("atom:id", "", ATOM_NS) or "").strip()
        title = (entry.findtext("atom:title", "", ATOM_NS) or "").strip()
        link_el = entry.find("atom:link", ATOM_NS)
        href = (link_el.attrib.get("href") if link_el is not None else "") or ""
        updated = (entry.findtext("atom:updated", "", ATOM_NS) or "").strip()
        content = (entry.findtext("atom:content", "", ATOM_NS) or "").strip()
        author = (entry.findtext("atom:author/atom:name", "", ATOM_NS) or "").strip()
        snippet = clean_html_text(content or title)
        matched = _match_keyword(title, snippet, keywords)
        out.append(
            SignalItem(
                source="reddit",
                platform=f"reddit/r/{sub}" if sub else "reddit",
                external_id=entry_id or href,
                title=title,
                url=href,
                author=author,
                published_at=updated,
                snippet=snippet,
                matched_keyword=matched,
                meta={"subreddit": sub, "transport": "reddit_rss"},
            )
        )
    return out


def _parse_arctic_shift(raw_json: str, sub: str, keywords: list[str]) -> list[SignalItem]:
    obj = json.loads(raw_json)
    rows = obj.get("data") or []
    out: list[SignalItem] = []
    for post in rows:
        if not isinstance(post, dict):
            continue
        post_id = str(post.get("id") or "").strip()
        title = str(post.get("title") or "").strip()
        if not post_id or not title:
            continue
        permalink = str(post.get("permalink") or "").strip()
        url = (
            f"https://www.reddit.com{permalink}"
            if permalink.startswith("/")
            else str(post.get("url") or f"https://www.reddit.com/comments/{post_id}")
        )
        snippet = clean_html_text(post.get("selftext") or title)
        sr = str(post.get("subreddit") or sub).strip()
        out.append(
            SignalItem(
                source="reddit",
                platform=f"reddit/r/{sr}" if sr else "reddit",
                external_id=post_id,
                title=title,
                url=url,
                author=str(post.get("author") or "").strip(),
                published_at=_from_utc_ts(post.get("created_utc")),
                snippet=snippet,
                matched_keyword=_match_keyword(title, snippet, keywords),
                score=int(post.get("score") or 0),
                comments_count=int(post.get("num_comments") or 0),
                meta={"subreddit": sr, "transport": "arctic_shift"},
            )
        )
    return out


def fetch_reddit(
    keywords: list[str],
    subreddits: list[str] | None = None,
    *,
    limit: int = 10,
    getter: FetchFn = http_get,
) -> tuple[list[SignalItem], list[str]]:
    """Fetch Reddit posts via www.reddit.com JSON -> RSS -> Arctic Shift mirror fallback."""
    items: list[SignalItem] = []
    errors: list[str] = []
    seen_ids: set[str] = set()
    subs = [s.lstrip("r/").strip() for s in (subreddits or ["SaaS", "webdev"]) if s.strip()]

    def _extend_unique(candidates: list[SignalItem]) -> None:
        for cand in candidates:
            if cand.external_id not in seen_ids:
                seen_ids.add(cand.external_id)
                items.append(cand)

    # Probe global Reddit JSON once; immediately switch all subs to fallback on 403/429
    direct_blocked = False
    for kw in keywords[:2]:
        cleaned = kw.replace('"', "").strip()
        if not cleaned:
            continue
        q_url = "https://www.reddit.com/search.json?" + urllib.parse.urlencode(
            {"q": cleaned, "sort": "new", "t": "week", "limit": str(max(1, min(20, limit)))}
        )
        status, body = getter(q_url, REDDIT_JSON_HEADERS, 6)
        if status == 200:
            try:
                _extend_unique(_parse_reddit_listing(body, kw))
                continue
            except Exception as exc:
                errors.append(f"reddit_search({cleaned}): parse error ({exc})")
        elif status in (0, 403, 429):
            direct_blocked = True
            break

    def _scan_sub(sub_clean: str) -> tuple[list[SignalItem], str | None]:
        if not direct_blocked:
            sub_url = f"https://www.reddit.com/r/{urllib.parse.quote(sub_clean)}/new.json?limit={max(1, min(25, limit))}"
            st, body = getter(sub_url, REDDIT_JSON_HEADERS, 6)
            if st == 200:
                try:
                    raw = _parse_reddit_listing(body, "", fallback_sub=sub_clean)
                    for post in raw:
                        post.matched_keyword = _match_keyword(post.title, post.snippet, keywords)
                    matched = [p for p in raw if p.matched_keyword]
                    return (matched or raw[:4]), None
                except Exception:
                    pass

            rss_url = f"https://www.reddit.com/r/{urllib.parse.quote(sub_clean)}/new/.rss?limit={max(1, min(20, limit))}"
            st_rss, body_rss = getter(rss_url, REDDIT_JSON_HEADERS, 6)
            if st_rss == 200 and "<feed" in body_rss:
                try:
                    raw_rss = _parse_reddit_rss(body_rss, sub_clean, keywords)
                    matched = [p for p in raw_rss if p.matched_keyword]
                    return (matched or raw_rss[:4]), None
                except Exception:
                    pass

        # Fast single-request Arctic Shift subreddit scan
        arc_sub = f"{ARCTIC_ENDPOINT}?" + urllib.parse.urlencode(
            {"subreddit": sub_clean, "sort": "desc", "limit": str(max(10, min(25, limit * 2)))}
        )
        st_arc, body_arc = getter(arc_sub, None, 8)
        if st_arc == 200:
            try:
                parsed = _parse_arctic_shift(body_arc, sub_clean, keywords)
                matched = [p for p in parsed if p.matched_keyword]
                return (matched or parsed[:4]), None
            except Exception as exc:
                return [], f"reddit/r/{sub_clean}(arctic): {exc}"
        return [], f"reddit/r/{sub_clean}: HTTP {st_arc} across JSON/RSS/ArcticShift"

    if subs:
        with ThreadPoolExecutor(max_workers=min(4, len(subs))) as pool:
            futs = [pool.submit(_scan_sub, s) for s in subs[:5]]
            for fut in as_completed(futs):
                sub_items, err = fut.result()
                _extend_unique(sub_items)
                if err:
                    errors.append(err)

    return items, errors
