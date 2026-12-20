"""Zero-key Atlassian Statuspage v2 JSON outage & degradation monitor."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import json
import re

from ..config import StatuspageTarget
from ..models import SignalItem
from ..scoring import parse_iso_datetime
from .http import FetchFn, clean_html_text, http_get

_POP_COLO_RE = re.compile(r"\([A-Z]{3}\)$")


def _scan_one_statuspage(
    target: StatuspageTarget,
    cutoff: datetime,
    getter: FetchFn,
) -> tuple[list[SignalItem], list[str]]:
    base = target.url.rstrip("/")
    items: list[SignalItem] = []
    errors: list[str] = []

    status, body = getter(f"{base}/api/v2/incidents.json", None, 7)
    if status != 200:
        return [], [f"statuspage({target.name}): HTTP {status} on incidents.json"]
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        return [], [f"statuspage({target.name}): invalid JSON ({exc})"]

    for inc in data.get("incidents") or []:
        inc_id = str(inc.get("id") or "").strip()
        name = str(inc.get("name") or "").strip()
        inc_status = str(inc.get("status") or "").strip().lower()
        impact = str(inc.get("impact") or "none").strip().lower()
        created_at = str(inc.get("created_at") or inc.get("updated_at") or "").strip()
        resolved_at = str(inc.get("resolved_at") or "").strip()
        pub_dt = parse_iso_datetime(created_at)
        is_active = inc_status not in ("resolved", "postmortem")
        if not is_active and pub_dt is not None and pub_dt < cutoff:
            continue

        updates = inc.get("incident_updates") or []
        latest_note = clean_html_text((updates[0] or {}).get("body", "")) if updates else ""
        comp_names = [
            str(c.get("name") or "")
            for c in (inc.get("components") or [])
            if isinstance(c, dict) and c.get("name")
        ]
        snippet_parts = [
            f"Status: {inc_status or 'unknown'} | Impact: {impact}",
            f"Components: {', '.join(comp_names[:5])}" if comp_names else "",
            latest_note,
        ]
        items.append(
            SignalItem(
                source="statuspage",
                platform=f"statuspage:{target.name}",
                external_id=inc_id or f"{target.name}-{created_at}",
                title=f"[{target.name}] {name}",
                url=str(inc.get("shortlink") or base),
                author=target.name,
                published_at=created_at,
                snippet=" — ".join(p for p in snippet_parts if p),
                category="outage",
                meta={
                    "vendor": target.name,
                    "status": inc_status,
                    "impact": impact,
                    "resolved_at": resolved_at,
                    "components": comp_names,
                },
            )
        )

    sum_st, sum_body = getter(f"{base}/api/v2/summary.json", None, 6)
    if sum_st == 200:
        try:
            summary = json.loads(sum_body)
            degraded = [
                c
                for c in (summary.get("components") or [])
                if isinstance(c, dict)
                and str(c.get("status") or "operational").lower() != "operational"
                and not _POP_COLO_RE.search(str(c.get("name") or "").strip())
            ]
            for comp in degraded[:2]:
                cname = str(comp.get("name") or "component").strip()
                cst = str(comp.get("status") or "degraded").strip()
                cid = str(comp.get("id") or cname).strip()
                items.append(
                    SignalItem(
                        source="statuspage",
                        platform=f"statuspage:{target.name}",
                        external_id=f"comp-{target.name}-{cid}-{cst}",
                        title=f"[{target.name}] Component degraded: {cname} ({cst})",
                        url=base,
                        author=target.name,
                        published_at=str(comp.get("updated_at") or ""),
                        snippet=f"Live component state `{cst}` detected on {base}/api/v2/summary.json.",
                        category="outage",
                        meta={"vendor": target.name, "status": cst, "impact": "minor", "component": cname},
                    )
                )
        except Exception:
            pass

    return items, errors


def fetch_statuspages(
    targets: list[StatuspageTarget],
    *,
    lookback_hours: int = 168,
    getter: FetchFn = http_get,
) -> tuple[list[SignalItem], list[str]]:
    """Poll Statuspage /api/v2/incidents.json & summary.json endpoints concurrently."""
    if not targets:
        return [], []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max(1, lookback_hours))
    items: list[SignalItem] = []
    errors: list[str] = []

    with ThreadPoolExecutor(max_workers=min(6, len(targets))) as pool:
        futs = [pool.submit(_scan_one_statuspage, t, cutoff, getter) for t in targets]
        for fut in as_completed(futs):
            t_items, t_errs = fut.result()
            items.extend(t_items)
            errors.extend(t_errs)
    return items, errors
