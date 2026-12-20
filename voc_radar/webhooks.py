"""Native webhook senders for Slack, Discord, Feishu (Lark), and Telegram."""
from __future__ import annotations

import html
from typing import Any

from .config import WebhookConfig
from .digest import _item_from_any
from .models import SignalItem
from .sources.http import PostFn, http_post_json


def _summarize_lines(items: list[SignalItem], limit: int = 8) -> list[str]:
    lines: list[str] = []
    for it in items[:limit]:
        lines.append(
            f"[{it.urgency}] [{it.category}] ({it.platform}) {it.title[:90]} -> {it.url}"
        )
    return lines


def build_slack_payload(project: str, items: list[SignalItem]) -> dict[str, Any]:
    lines = _summarize_lines(items, limit=8)
    header = f"voc-radar [{project}]: {len(items)} high-priority signal(s)"
    blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": header[:140]}},
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "\n".join(
                    f"• *[{it.urgency}] {it.category}* `{it.platform}` — <{it.url}|{it.title[:80]}>"
                    for it in items[:8]
                )[:2900],
            },
        },
    ]
    return {"text": f"{header}\n" + "\n".join(lines), "blocks": blocks}


def build_discord_payload(project: str, items: list[SignalItem]) -> dict[str, Any]:
    max_urgency = max((it.urgency for it in items), default=20)
    color = 0xDC2626 if max_urgency >= 70 else (0xF59E0B if max_urgency >= 45 else 0x0EA5E9)
    desc = "\n".join(
        f"**[{it.urgency}] `{it.category}`** `{it.platform}` — [{it.title[:80]}]({it.url})"
        for it in items[:8]
    )[:3800]
    return {
        "embeds": [
            {
                "title": f"voc-radar · {project} ({len(items)} signals)",
                "description": desc,
                "color": color,
            }
        ]
    }


def build_feishu_payload(project: str, items: list[SignalItem]) -> dict[str, Any]:
    md_lines = "\n".join(
        f"- **[{it.urgency}] `{it.category}`** `{it.platform}`: [{it.title[:80]}]({it.url})"
        for it in items[:8]
    )
    max_urgency = max((it.urgency for it in items), default=20)
    template = "red" if max_urgency >= 70 else ("orange" if max_urgency >= 45 else "blue")
    return {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": f"voc-radar · {project} ({len(items)} signals)"},
                "template": template,
            },
            "elements": [{"tag": "markdown", "content": md_lines[:3800]}],
        },
    }


def build_telegram_payload(chat_id: str, project: str, items: list[SignalItem]) -> dict[str, Any]:
    rows = [f"<b>voc-radar · {html.escape(project)}</b> ({len(items)} signals)"]
    for it in items[:8]:
        title = html.escape(it.title[:90])
        url = html.escape(it.url, quote=True)
        plat = html.escape(it.platform)
        cat = html.escape(it.category)
        rows.append(f'• <b>[{it.urgency}]</b> <code>{cat}</code> ({plat})\n<a href="{url}">{title}</a>')
    text = "\n".join(rows)[:4000]
    return {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }


def dispatch_webhooks(
    wh: WebhookConfig,
    *,
    project: str,
    raw_items: list[SignalItem | dict[str, Any]],
    dry_run: bool = False,
    poster: PostFn = http_post_json,
) -> list[dict[str, Any]]:
    """Send signal summaries to every configured Slack, Discord, Feishu, or Telegram target."""
    items = [_item_from_any(it) for it in raw_items]
    if not items:
        return []

    targets: list[tuple[str, str, dict[str, Any]]] = []
    if wh.slack:
        targets.append(("slack", wh.slack, build_slack_payload(project, items)))
    if wh.discord:
        targets.append(("discord", wh.discord, build_discord_payload(project, items)))
    if wh.feishu:
        targets.append(("feishu", wh.feishu, build_feishu_payload(project, items)))
    if wh.telegram_bot_token and wh.telegram_chat_id:
        tg_url = f"https://api.telegram.org/bot{wh.telegram_bot_token}/sendMessage"
        targets.append(("telegram", tg_url, build_telegram_payload(wh.telegram_chat_id, project, items)))

    results: list[dict[str, Any]] = []
    for channel, url, payload in targets:
        if dry_run:
            results.append({"channel": channel, "dry_run": True, "ok": True, "payload": payload})
            continue
        status, body = poster(url, payload, None, 12)
        results.append(
            {
                "channel": channel,
                "dry_run": False,
                "ok": 200 <= status < 300,
                "http_status": status,
                "response_preview": body[:160],
            }
        )
    return results
