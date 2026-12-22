"""Command-line entrypoint for voc-radar."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Any

from . import __version__
from .config import DEFAULT_RADAR_YAML, PRESETS, get_preset_yaml, load_config, parse_config
from .digest import render_markdown_digest, to_json, to_jsonl, to_yaml
from .engine import run_scan
from .mcp import serve_stdio
from .sources import EVERYINFRA_RATE_TABLE
from .store import RadarStore
from .webhooks import dispatch_webhooks
from .yaml_lite import load_yaml_text

GHA_CRON_TEMPLATE = """\
name: voc-radar-daily
on:
  schedule:
    - cron: '0 1 * * *'
  workflow_dispatch:

jobs:
  radar:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install voc-radar
      - name: Run zero-key VoC scan & notify
        env:
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}
          DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}
          FEISHU_WEBHOOK_URL: ${{ secrets.FEISHU_WEBHOOK_URL }}
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
          EVERYINFRA_API_KEY: ${{ secrets.EVERYINFRA_API_KEY }}
        run: voc-radar scan --config radar.yaml --out digest.md --only-new --notify
      - uses: actions/upload-artifact@v4
        with:
          name: voc-radar-digest
          path: |
            digest.md
            voc_radar.db
"""


def _choose_format(args: argparse.Namespace) -> str:
    if getattr(args, "json", False):
        return "json"
    if getattr(args, "jsonl", False):
        return "jsonl"
    if getattr(args, "yaml", False):
        return "yaml"
    if getattr(args, "md", False):
        return "md"
    return "md"


def _emit(payload: Any, *, fmt: str, markdown_text: str | None = None) -> None:
    if fmt == "json":
        print(to_json(payload))
    elif fmt == "jsonl":
        rows = payload.get("signals") if isinstance(payload, dict) and "signals" in payload else payload
        print(to_jsonl(rows if isinstance(rows, list) else [rows]))
    elif fmt == "yaml":
        print(to_yaml(payload))
    else:
        print(markdown_text if markdown_text is not None else to_yaml(payload), end="")


def _add_format_flags(parser: argparse.ArgumentParser) -> None:
    grp = parser.add_mutually_exclusive_group()
    grp.add_argument("--md", action="store_true", help="Output clean Markdown digest (default)")
    grp.add_argument("--json", action="store_true", help="Output JSON")
    grp.add_argument("--jsonl", action="store_true", help="Output JSON Lines")
    grp.add_argument("--yaml", action="store_true", help="Output compact YAML")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="voc-radar",
        description="Zero-key VoC, outage & user-pain radar across Reddit, HN, GitHub Issues, RSS & Statuspage JSON.",
    )
    ap.add_argument("--version", action="version", version=f"voc-radar {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Write starter radar.yaml (and optional GitHub Actions workflow)")
    p_init.add_argument("--path", default="radar.yaml", help="Target YAML config path")
    p_init.add_argument("--preset", default="default", choices=sorted(PRESETS.keys()), help="Built-in YAML preset (default or google-cse-sunset)")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing config file")
    p_init.add_argument("--with-gha", action="store_true", help="Also write .github/workflows/voc-radar.yml")
    _add_format_flags(p_init)

    p_scan = sub.add_parser("scan", help="Scan enabled sources, deduplicate into SQLite, emit digest & alerts")
    p_scan.add_argument("-c", "--config", default="radar.yaml", help="Path to radar.yaml")
    p_scan.add_argument("--preset", default="default", choices=sorted(PRESETS.keys()), help="Zero-config fallback preset when radar.yaml is omitted")
    p_scan.add_argument("--db", default="", help="Override SQLite DB path")
    p_scan.add_argument("-k", "--keyword", action="append", default=[], help="Override/append keyword(s)")
    p_scan.add_argument("-o", "--out", default="", help="Write Markdown digest to file")
    p_scan.add_argument("--only-new", action="store_true", help="Render only net-new signals in digest")
    p_scan.add_argument("--notify", action="store_true", help="Dispatch configured Slack/Discord/Feishu/Telegram webhooks")
    p_scan.add_argument("--notify-dry-run", action="store_true", help="Build webhook payloads without sending")
    p_scan.add_argument("--dry-run", action="store_true", help="Validate config & print scan plan without HTTP calls")
    _add_format_flags(p_scan)

    p_dig = sub.add_parser("digest", help="Render digest from existing SQLite signals")
    p_dig.add_argument("-c", "--config", default="", help="Optional radar.yaml path")
    p_dig.add_argument("--db", default="voc_radar.db", help="SQLite DB path")
    p_dig.add_argument("--hours", type=int, default=72, help="Lookback window in hours")
    p_dig.add_argument("--min-urgency", type=int, default=0, help="Minimum urgency 0-100")
    p_dig.add_argument("--limit", type=int, default=30, help="Maximum rows")
    p_dig.add_argument("-o", "--out", default="", help="Write Markdown digest to file")
    _add_format_flags(p_dig)

    p_not = sub.add_parser("notify", help="Push top recent signals from SQLite to configured webhooks")
    p_not.add_argument("-c", "--config", default="radar.yaml", help="Path to radar.yaml")
    p_not.add_argument("--db", default="", help="Override SQLite DB path")
    p_not.add_argument("--hours", type=int, default=24)
    p_not.add_argument("--min-urgency", type=int, default=30)
    p_not.add_argument("--limit", type=int, default=10)
    p_not.add_argument("--dry-run", action="store_true", help="Print webhook payloads without sending")
    _add_format_flags(p_not)

    p_st = sub.add_parser("status", help="Show SQLite signal statistics and last scan health")
    p_st.add_argument("--db", default="voc_radar.db")
    _add_format_flags(p_st)

    p_prov = sub.add_parser("providers", help="List built-in zero-key sources and optional extended cloud rates")
    _add_format_flags(p_prov)

    sub.add_parser("mcp", help="Run JSON-RPC 2.0 MCP server over stdio")

    args = ap.parse_args(argv)
    fmt = _choose_format(args)

    if args.cmd == "mcp":
        return serve_stdio()

    if args.cmd == "init":
        target = Path(args.path)
        if target.exists() and not args.force:
            print(f"Config already exists: {target} (pass --force to overwrite)", file=sys.stderr)
            return 2
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(get_preset_yaml(args.preset), encoding="utf-8")
        written = [str(target)]
        if args.with_gha:
            gha_path = target.parent / ".github" / "workflows" / "voc-radar.yml"
            gha_path.parent.mkdir(parents=True, exist_ok=True)
            gha_path.write_text(GHA_CRON_TEMPLATE, encoding="utf-8")
            written.append(str(gha_path))
        payload = {"ok": True, "preset": args.preset, "created": written, "next": f"voc-radar scan --config {target}"}
        _emit(payload, fmt=fmt, markdown_text=f"Initialized ({args.preset}): {', '.join(written)}\nNext: voc-radar scan --config {target}\n")
        return 0

    if args.cmd == "providers":
        payload = {
            "zero_key_builtin": [
                {"source": "hackernews", "endpoint": "hn.algolia.com/api/v1/search_by_date", "key_required": False},
                {"source": "reddit", "endpoint": "reddit.com JSON + RSS + Arctic Shift fallback", "key_required": False},
                {"source": "github_issues", "endpoint": "api.github.com/search/issues (optional GITHUB_TOKEN)", "key_required": False},
                {"source": "rss", "endpoint": "Any RSS 2.0 / Atom URL", "key_required": False},
                {"source": "statuspage", "endpoint": "Any Statuspage /api/v2/incidents.json + summary.json", "key_required": False},
            ],
            "optional_extended": {
                "provider": "everyinfra",
                "get_api_key_url": "https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en",
                "docs_url": "https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en",
                "billing": "Pay-as-you-go USD ($0/mo subscription, zero idle seat fee)",
                "platforms": EVERYINFRA_RATE_TABLE,
            },
        }
        md = (
            "# voc-radar Providers\n\n"
            "## Zero-Key Built-In Sources ($0 forever)\n"
            "- `hackernews` (Algolia API)\n- `reddit` (Public JSON + RSS + Arctic Shift mirror)\n"
            "- `github_issues` (GitHub Issue Search)\n- `rss` (RSS 2.0 & Atom feeds)\n"
            "- `statuspage` (Statuspage v2 `incidents.json` + `summary.json`)\n\n"
            "## Optional Extended Social (`provider: everyinfra` · Pay-as-you-go USD)\n"
            "- `xiaohongshu` (`$5.56/1K`) · `douyin` (`$8.33/1K` search, `$0.56/1K` comments) · "
            "`tiktok` (`$0.56/1K`) · `twitter` (`$0.79/1K`) · `youtube` (`$0.78/1K` search, `$0.56/1K` comments)\n"
            "- Get API Key: https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en\n"
        )
        _emit(payload, fmt=fmt, markdown_text=md)
        return 0

    if args.cmd == "status":
        with RadarStore(args.db) as store:
            st = store.stats()
        md = (
            f"# voc-radar Store Status\n\n"
            f"- DB: `{st['db_path']}`\n"
            f"- Total Signals: `{st['total_signals']}`\n"
            f"- Categories: `{st['by_category']}`\n"
            f"- Sources: `{st['by_source']}`\n"
            f"- Last Run: `{st['last_run']}`\n"
        )
        _emit(st, fmt=fmt, markdown_text=md)
        return 0

    if args.cmd == "digest":
        cfg = load_config(args.config) if args.config else None
        db_path = cfg.db_path if cfg else args.db
        project = cfg.project if cfg else "voc-radar"
        with RadarStore(db_path) as store:
            items = store.recent_signals(
                hours=args.hours, limit=args.limit, min_urgency=args.min_urgency
            )
        md = render_markdown_digest(items, project=project)
        if args.out:
            Path(args.out).write_text(md, encoding="utf-8")
        _emit({"project": project, "count": len(items), "signals": [i.to_dict() for i in items]}, fmt=fmt, markdown_text=md)
        return 0

    preset_name = getattr(args, "preset", "default")
    cfg_path = Path(args.config)
    if preset_name != "default" and args.config == "radar.yaml":
        cfg = parse_config(load_yaml_text(get_preset_yaml(preset_name)))
    else:
        cfg = load_config(cfg_path) if cfg_path.exists() else parse_config(load_yaml_text(get_preset_yaml(preset_name)))
    if args.db:
        cfg.db_path = args.db

    if args.cmd == "notify":
        with RadarStore(cfg.db_path) as store:
            items = store.recent_signals(
                hours=args.hours, limit=args.limit, min_urgency=args.min_urgency
            )
        res = dispatch_webhooks(
            cfg.webhooks, project=cfg.project, raw_items=items, dry_run=args.dry_run
        )
        _emit({"ok": True, "count": len(items), "webhooks": res}, fmt=fmt)
        return 0

    if args.cmd == "scan":
        if args.keyword:
            cfg.keywords = args.keyword
        res = run_scan(cfg, dry_run=args.dry_run)
        chosen = res["new_signals"] if args.only_new else res["signals"]
        wh_results: list[dict[str, Any]] = []
        if not args.dry_run and (args.notify or args.notify_dry_run):
            alert_items = res["new_signals"] or res["signals"][:5]
            wh_results = dispatch_webhooks(
                cfg.webhooks,
                project=cfg.project,
                raw_items=alert_items,
                dry_run=bool(args.notify_dry_run),
            )
            res["webhooks"] = wh_results
        md = render_markdown_digest(
            chosen,
            project=cfg.project,
            new_count=res["new_count"],
            errors=res["errors"],
        )
        if args.out and not args.dry_run:
            Path(args.out).write_text(md, encoding="utf-8")
        _emit(res, fmt=fmt, markdown_text=md)
        return 0

    return 1
