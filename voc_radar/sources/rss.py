"""Zero-key RSS 2.0 and Atom XML feed fetcher."""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import urllib.parse
import xml.etree.ElementTree as ET

from ..models import SignalItem
from .http import FetchFn, clean_html_text, http_get

ATOM_NS = "{http://www.w3.org/2005/Atom}"


def _normalize_feed_date(raw: str) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    try:
        dt = parsedate_to_datetime(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        pass
    if text.endswith("Z"):
        return text
    try:
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return text


def parse_feed_xml(xml_text: str, feed_url: str, *, limit: int = 10) -> list[SignalItem]:
    """Parse RSS 2.0 or Atom XML text into SignalItems."""
    root = ET.fromstring(xml_text)
    host = urllib.parse.urlparse(feed_url).netloc or "rss"
    out: list[SignalItem] = []

    if root.tag == f"{ATOM_NS}feed" or root.tag.endswith("feed"):
        entries = root.findall(f"{ATOM_NS}entry") or root.findall("entry")
        for entry in entries[:limit]:
            eid = (
                entry.findtext(f"{ATOM_NS}id")
                or entry.findtext("id")
                or ""
            ).strip()
            title = (
                entry.findtext(f"{ATOM_NS}title")
                or entry.findtext("title")
                or ""
            ).strip()
            href = ""
            for link in entry.findall(f"{ATOM_NS}link") + entry.findall("link"):
                rel = link.attrib.get("rel", "alternate")
                if rel == "alternate" and link.attrib.get("href"):
                    href = link.attrib["href"].strip()
                    break
                if not href and link.attrib.get("href"):
                    href = link.attrib["href"].strip()
            pub = _normalize_feed_date(
                entry.findtext(f"{ATOM_NS}updated")
                or entry.findtext(f"{ATOM_NS}published")
                or entry.findtext("updated")
                or entry.findtext("published")
                or ""
            )
            body_raw = (
                entry.findtext(f"{ATOM_NS}content")
                or entry.findtext(f"{ATOM_NS}summary")
                or entry.findtext("content")
                or entry.findtext("summary")
                or ""
            )
            author = (
                entry.findtext(f"{ATOM_NS}author/{ATOM_NS}name")
                or entry.findtext("author/name")
                or ""
            ).strip()
            if not title and not href:
                continue
            out.append(
                SignalItem(
                    source="rss",
                    platform=f"rss:{host}",
                    external_id=eid or href or title,
                    title=title or href,
                    url=href or feed_url,
                    author=author,
                    published_at=pub,
                    snippet=clean_html_text(body_raw or title),
                    meta={"feed_url": feed_url},
                )
            )
        return out

    # RSS 2.0 <rss><channel><item>
    channel_items = root.findall("./channel/item") or root.findall(".//item")
    for entry in channel_items[:limit]:
        title = (entry.findtext("title") or "").strip()
        href = (entry.findtext("link") or "").strip()
        guid = (entry.findtext("guid") or href or title).strip()
        pub = _normalize_feed_date(
            entry.findtext("pubDate") or entry.findtext("{http://purl.org/dc/elements/1.1/}date") or ""
        )
        desc = entry.findtext("description") or ""
        author = (entry.findtext("author") or entry.findtext("{http://purl.org/dc/elements/1.1/}creator") or "").strip()
        if not title and not href:
            continue
        out.append(
            SignalItem(
                source="rss",
                platform=f"rss:{host}",
                external_id=guid,
                title=title or href,
                url=href or feed_url,
                author=author,
                published_at=pub,
                snippet=clean_html_text(desc or title),
                meta={"feed_url": feed_url},
            )
        )
    return out


def fetch_rss(
    feeds: list[str],
    *,
    keywords: list[str] | None = None,
    limit: int = 10,
    getter: FetchFn = http_get,
) -> tuple[list[SignalItem], list[str]]:
    """Fetch RSS/Atom feeds and optionally prioritize keyword hits cleanly."""
    items: list[SignalItem] = []
    errors: list[str] = []
    kw_list = [k.replace('"', "").strip().lower() for k in (keywords or []) if k.strip()]

    for feed_url in feeds:
        url = feed_url.strip()
        if not url:
            continue
        status, body = getter(url, None, 12)
        if status != 200:
            errors.append(f"rss({url}): HTTP {status}")
            continue
        try:
            parsed = parse_feed_xml(body, url, limit=max(1, limit))
        except ET.ParseError as exc:
            errors.append(f"rss({url}): XML parse error ({exc})")
            continue
        for item in parsed:
            txt = f"{item.title}\n{item.snippet}".lower()
            for kw in kw_list:
                toks = [t for t in kw.split() if len(t) >= 2]
                if toks and all(t in txt for t in toks):
                    item.matched_keyword = kw
                    break
            items.append(item)
    return items, errors
