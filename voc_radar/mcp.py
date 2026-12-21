"""Minimal zero-dependency JSON-RPC 2.0 stdio MCP server for voc-radar."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

from . import __version__
from .config import DEFAULT_RADAR_YAML, PRESETS, get_preset_yaml, load_config, parse_config
from .digest import render_markdown_digest
from .engine import run_scan
from .store import RadarStore
from .yaml_lite import load_yaml_text

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "voc_radar_init_config",
        "description": "Return a ready-to-run zero-key radar.yaml configuration template (supports preset='default' or 'google-cse-sunset').",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {
                "preset": {"type": "string", "enum": sorted(PRESETS.keys()), "default": "default"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "voc_radar_scan",
        "description": "Scan zero-key Reddit, Hacker News, GitHub Issues, RSS, and Statuspage sources cleanly with SQLite dedup.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
        "inputSchema": {
            "type": "object",
            "properties": {
                "config_path": {"type": "string", "description": "Optional path to radar.yaml"},
                "preset": {"type": "string", "enum": sorted(PRESETS.keys()), "default": "default"},
                "keywords": {"type": "array", "items": {"type": "string"}, "description": "Override keywords"},
                "dry_run": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "voc_radar_digest",
        "description": "Render Markdown or JSON digest from previously stored SQLite radar signals.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {
                "db_path": {"type": "string", "default": "voc_radar.db"},
                "hours": {"type": "integer", "default": 72},
                "min_urgency": {"type": "integer", "default": 0},
                "limit": {"type": "integer", "default": 25},
                "format": {"type": "string", "enum": ["markdown", "json"], "default": "markdown"},
            },
        },
    },
    {
        "name": "voc_radar_status",
        "description": "Inspect local SQLite signal counts, category breakdown, and latest run health.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "inputSchema": {
            "type": "object",
            "properties": {"db_path": {"type": "string", "default": "voc_radar.db"}},
        },
    },
]


def handle_mcp_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP message and return response dict or None for notifications."""
    req_id = req.get("id")
    method = str(req.get("method") or "")
    params = req.get("params") if isinstance(req.get("params"), dict) else {}

    if method == "notifications/initialized" or req_id is None:
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "voc-radar", "version": __version__},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}
    if method == "tools/call":
        name = str(params.get("name") or "")
        args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        try:
            if name == "voc_radar_init_config":
                text = get_preset_yaml(str(args.get("preset") or "default"))
            elif name == "voc_radar_scan":
                cfg_path = args.get("config_path")
                preset_name = str(args.get("preset") or "default")
                cfg = (
                    load_config(str(cfg_path))
                    if cfg_path and Path(str(cfg_path)).exists()
                    else parse_config(load_yaml_text(get_preset_yaml(preset_name)))
                )
                if isinstance(args.get("keywords"), list) and args["keywords"]:
                    cfg.keywords = [str(k) for k in args["keywords"] if str(k).strip()]
                res = run_scan(cfg, dry_run=bool(args.get("dry_run", False)))
                text = json.dumps(res, ensure_ascii=False, indent=2)
            elif name == "voc_radar_digest":
                db_path = str(args.get("db_path") or "voc_radar.db")
                with RadarStore(db_path) as store:
                    items = store.recent_signals(
                        hours=int(args.get("hours") or 72),
                        limit=int(args.get("limit") or 25),
                        min_urgency=int(args.get("min_urgency") or 0),
                    )
                if str(args.get("format") or "markdown") == "json":
                    text = json.dumps([it.to_dict() for it in items], ensure_ascii=False, indent=2)
                else:
                    text = render_markdown_digest(items)
            elif name == "voc_radar_status":
                db_path = str(args.get("db_path") or "voc_radar.db")
                with RadarStore(db_path) as store:
                    text = json.dumps(store.stats(), ensure_ascii=False, indent=2)
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {name}"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": text}], "isError": False},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> int:
    """Run blocking JSON-RPC 2.0 MCP server reading stdin line-by-line."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue
        reply = handle_mcp_request(req)
        if reply is not None:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0
