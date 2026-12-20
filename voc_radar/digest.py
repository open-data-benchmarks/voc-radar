"""Markdown briefing, JSON, JSONL, and clean YAML output renderers."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from typing import Any

from .models import SignalItem


def _escape_md(text: str) -> str:
    return str(text or "").replace("\n", " ").replace("|", "\\|").strip()


def _item_from_any(raw: SignalItem | dict[str, Any]) -> SignalItem:
    if isinstance(raw, SignalItem):
        return raw
    return SignalItem(
        source=str(raw.get("source") or ""),
        platform=str(raw.get("platform") or ""),
        external_id=str(raw.get("external_id") or ""),
        title=str(raw.get("title") or ""),
        url=str(raw.get("url") or ""),
        author=str(raw.get("author") or ""),
        published_at=str(raw.get("published_at") or ""),
        snippet=str(raw.get("snippet") or ""),
        matched_keyword=str(raw.get("matched_keyword") or ""),
        score=int(raw.get("score") or 0),
        comments_count=int(raw.get("comments_count") or 0),
        category=str(raw.get("category") or "mention"),
        urgency=int(raw.get("urgency") or 20),
        signals=list(raw.get("signals") or []),
        meta=dict(raw.get("meta") or {}),
        fingerprint=str(raw.get("fingerprint") or ""),
    )


def render_markdown_digest(
    items: list[SignalItem | dict[str, Any]],
    *,
    project: str = "voc-radar",
    new_count: int | None = None,
    errors: list[str] | None = None,
    generated_at: str | None = None,
) -> str:
    """Render clean developer-friendly Markdown VoC & outage briefing."""
    normalized = [_item_from_any(it) for it in items]
    stamp = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    by_cat = Counter(it.category for it in normalized)
    by_src = Counter(it.source for it in normalized)

    lines: list[str] = [
        f"# `{project}` Daily VoC & Error Radar",
        "",
        f"- **Generated**: `{stamp}`",
        f"- **Total Signals**: `{len(normalized)}`"
        + (f" (`{new_count}` net-new)" if new_count is not None else ""),
        f"- **Categories**: "
        + (", ".join(f"`{k}`={v}" for k, v in by_cat.most_common()) or "`none`"),
        f"- **Sources**: "
        + (", ".join(f"`{k}`={v}" for k, v in by_src.most_common()) or "`none`"),
        "",
    ]

    status_items = [it for it in normalized if it.source == "statuspage"]
    if status_items:
        lines.extend(
            [
                "## Statuspage Incidents & Degradations",
                "",
                "| Urgency | Vendor / Title | Published | Summary | Link |",
                "|---:|---|---|---|---|",
            ]
        )
        for it in status_items[:15]:
            lines.append(
                f"| `{it.urgency}` | {_escape_md(it.title)} | `{it.published_at[:16]}` | "
                f"{_escape_md(it.snippet[:120])} | [status]({it.url}) |"
            )
        lines.append("")

    forum_items = [it for it in normalized if it.source != "statuspage"]
    lines.extend(["## Top Developer Pain & Discussion Signals", ""])
    if not forum_items:
        lines.append("_No discussion signals matched current thresholds._\n")
    else:
        lines.extend(
            [
                "| Urgency | Category | Source | Title | Engagement | Link |",
                "|---:|---|---|---|---|---|",
            ]
        )
        for it in forum_items[:30]:
            eng = f"{it.comments_count}c / {it.score}p"
            lines.append(
                f"| `{it.urgency}` | `{it.category}` | `{it.platform}` | "
                f"{_escape_md(it.title[:96])} | `{eng}` | [open]({it.url}) |"
            )
        lines.append("")

    if errors:
        lines.extend(["## Non-Fatal Fetch Warnings", ""])
        for err in errors[:15]:
            lines.append(f"- `{err}`")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _yaml_scalar(val: Any) -> str:
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    text = str(val).replace("\n", " ")
    if text == "" or any(c in text for c in (":", "#", "{", "}", "[", "]", '"', "'")):
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return text


def to_yaml(obj: Any, indent: int = 0) -> str:
    """Serialize dicts/lists cleanly to YAML without external dependencies."""
    prefix = "  " * indent
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        out: list[str] = []
        for k, v in obj.items():
            if isinstance(v, (dict, list)) and v:
                out.append(f"{prefix}{k}:")
                out.append(to_yaml(v, indent + 1))
            else:
                out.append(f"{prefix}{k}: {_yaml_scalar(v)}")
        return "\n".join(out)
    if isinstance(obj, list):
        if not obj:
            return "[]"
        out = []
        for item in obj:
            if isinstance(item, dict) and item:
                first = True
                for k, v in item.items():
                    lead = f"{prefix}- " if first else f"{prefix}  "
                    first = False
                    if isinstance(v, (dict, list)) and v:
                        out.append(f"{lead}{k}:")
                        out.append(to_yaml(v, indent + 2))
                    else:
                        out.append(f"{lead}{k}: {_yaml_scalar(v)}")
            elif isinstance(item, list) and item:
                out.append(f"{prefix}-")
                out.append(to_yaml(item, indent + 1))
            else:
                out.append(f"{prefix}- {_yaml_scalar(item)}")
        return "\n".join(out)
    return _yaml_scalar(obj)


def to_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def to_jsonl(items: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(row, ensure_ascii=False) for row in items)
