"""Offline unit tests for voc-radar (pure stdlib unittest, zero live network calls)."""
from __future__ import annotations

from contextlib import redirect_stdout
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from voc_radar.cli import main as cli_main
from voc_radar.config import DEFAULT_RADAR_YAML, GOOGLE_CSE_SUNSET_YAML, get_preset_yaml, load_config, parse_config
from voc_radar.digest import render_markdown_digest, to_yaml
from voc_radar.engine import run_scan
from voc_radar.mcp import handle_mcp_request
from voc_radar.models import SignalItem, canonicalize_url, make_fingerprint
from voc_radar.scoring import classify_and_score
from voc_radar.sources.everyinfra import fetch_everyinfra_extended, plan_everyinfra_extended
from voc_radar.sources.github_issues import fetch_github_issues
from voc_radar.sources.hackernews import fetch_hackernews
from voc_radar.sources.reddit import fetch_reddit
from voc_radar.sources.rss import parse_feed_xml
from voc_radar.sources.statuspage import fetch_statuspages
from voc_radar.store import RadarStore
from voc_radar.webhooks import (
    build_discord_payload,
    build_feishu_payload,
    build_slack_payload,
    build_telegram_payload,
    dispatch_webhooks,
)
from voc_radar.yaml_lite import load_yaml_text


class TestYamlAndConfig(unittest.TestCase):
    def test_yaml_lite_utf8_lists_dicts_and_env(self):
        os.environ["VOC_TEST_HOOK"] = "https://hooks.example.test/abc"
        try:
            sample = """
project: "小红书-radar"
lookback_hours: 48
keywords: [openai, "firecrawl error"]
sources:
  statuspages:
    enabled: true
    endpoints:
      - name: Jina
        url: https://status.jina.ai
webhooks:
  slack: ${VOC_TEST_HOOK}
  discord: ${MISSING_VAR:-}
"""
            parsed = load_yaml_text(sample)
            self.assertEqual(parsed["project"], "小红书-radar")
            self.assertEqual(parsed["lookback_hours"], 48)
            self.assertEqual(parsed["keywords"], ["openai", "firecrawl error"])
            self.assertEqual(parsed["sources"]["statuspages"]["endpoints"][0]["name"], "Jina")
            self.assertEqual(parsed["webhooks"]["slack"], "https://hooks.example.test/abc")
            self.assertEqual(parsed["webhooks"]["discord"], "")
        finally:
            os.environ.pop("VOC_TEST_HOOK", None)

    def test_default_yaml_parses_cleanly(self):
        cfg = parse_config(load_yaml_text(DEFAULT_RADAR_YAML))
        self.assertGreaterEqual(len(cfg.keywords), 4)
        self.assertTrue(cfg.hn_enabled)
        self.assertTrue(cfg.reddit_enabled)
        self.assertTrue(cfg.github_enabled)
        self.assertEqual(len(cfg.statuspages), 4)


class TestModelsScoringAndStore(unittest.TestCase):
    def test_canonicalize_and_fingerprint(self):
        u1 = canonicalize_url("https://News.YCombinator.com/item/?id=123&utm_source=x&ref=abc")
        u2 = canonicalize_url("https://news.ycombinator.com/item?id=123")
        self.assertEqual(u1, u2)
        self.assertEqual(
            make_fingerprint("hackernews", "123", u1, "Outage"),
            make_fingerprint("hackernews", "123", u2, "Outage"),
        )

    def test_classify_all_categories(self):
        now = datetime.now(timezone.utc)
        now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        cases = [
            ("Major outage on s.jina.ai 503", "outage"),
            ("Hit HTTP 429 rate limit repeatedly", "rate_limit"),
            ("Huge price hike making tool too expensive", "pricing_hike"),
            ("Looking for alternative to switch from old API", "migration_intent"),
            ("Playwright timeout exception on login", "bug_error"),
        ]
        for title, expected in cases:
            item = classify_and_score(
                SignalItem(
                    source="hackernews",
                    platform="hackernews",
                    external_id=expected,
                    title=title,
                    url="https://example.com/" + expected,
                    published_at=now_iso,
                    comments_count=20,
                ),
                keywords=[title.split()[0]],
                now=now,
            )
            self.assertEqual(item.category, expected)
            self.assertGreaterEqual(item.urgency, 45)

    def test_sqlite_dedup_and_stats(self):
        with RadarStore(":memory:") as store:
            it1 = SignalItem(
                source="hackernews",
                platform="hackernews",
                external_id="42",
                title="API rate limit hit 429",
                url="https://news.ycombinator.com/item?id=42",
                category="rate_limit",
                urgency=70,
                comments_count=5,
            )
            new_first = store.upsert_signals([it1])
            self.assertEqual(len(new_first), 1)
            it1_updated = SignalItem(
                source="hackernews",
                platform="hackernews",
                external_id="42",
                title="API rate limit hit 429",
                url="https://news.ycombinator.com/item?id=42",
                category="rate_limit",
                urgency=78,
                comments_count=22,
            )
            new_second = store.upsert_signals([it1_updated])
            self.assertEqual(len(new_second), 0)
            recent = store.recent_signals(hours=24)
            self.assertEqual(len(recent), 1)
            self.assertEqual(recent[0].comments_count, 22)
            st = store.stats()
            self.assertEqual(st["total_signals"], 1)
            self.assertEqual(st["by_category"]["rate_limit"], 1)


class TestSourcesOffline(unittest.TestCase):
    def test_hackernews_parser(self):
        def fake_get(url, hdrs, timeout):
            return 200, json.dumps(
                {
                    "hits": [
                        {
                            "objectID": "9991",
                            "title": "Anyone seeing 529 errors?",
                            "author": "alice",
                            "created_at": "2026-12-20T18:00:00Z",
                            "points": 45,
                            "num_comments": 19,
                            "story_text": "<p>High rate limit errors today</p>",
                        }
                    ]
                }
            )

        items, errs = fetch_hackernews(["rate limit"], getter=fake_get)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].url, "https://news.ycombinator.com/item?id=9991")
        self.assertIn("High rate limit errors", items[0].snippet)

    def test_reddit_403_falls_back_to_arctic_shift(self):
        def fake_get(url, hdrs, timeout):
            if "www.reddit.com" in url:
                return 403, "Blocked"
            if "arctic-shift.photon-reddit.com" in url:
                return 200, json.dumps(
                    {
                        "data": [
                            {
                                "id": "abc123",
                                "subreddit": "webdev",
                                "title": "Firecrawl error 502 since morning",
                                "selftext": "Looking for alternative",
                                "permalink": "/r/webdev/comments/abc123/firecrawl_error/",
                                "author": "dev1",
                                "created_utc": 1797790000,
                                "score": 12,
                                "num_comments": 8,
                            }
                        ]
                    }
                )
            return 404, ""

        items, errs = fetch_reddit(["firecrawl"], ["webdev"], getter=fake_get)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].meta["transport"], "arctic_shift")
        self.assertIn("r/webdev", items[0].platform)

    def test_github_issues_parser(self):
        def fake_get(url, hdrs, timeout):
            return 200, json.dumps(
                {
                    "items": [
                        {
                            "id": 7001,
                            "html_url": "https://github.com/org/repo/issues/55",
                            "repository_url": "https://api.github.com/repos/org/repo",
                            "title": "Timeout exception on /scrape",
                            "body": "Always timing out after 30s",
                            "state": "open",
                            "comments": 4,
                            "updated_at": "2026-12-20T17:00:00Z",
                            "user": {"login": "bob"},
                            "reactions": {"total_count": 6},
                        }
                    ]
                }
            )

        items, errs = fetch_github_issues(["timeout"], getter=fake_get)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].platform, "github:org/repo")

    def test_rss_and_atom_parsing(self):
        atom = """<?xml version="1.0" encoding="utf-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>tag:status:1</id>
            <title>Partial outage on search API</title>
            <link rel="alternate" href="https://status.example.com/incidents/1"/>
            <updated>2026-12-20T18:00:00Z</updated>
            <summary>Investigating elevated 503 rates.</summary>
          </entry>
        </feed>"""
        rss2 = """<?xml version="1.0" encoding="utf-8"?>
        <rss version="2.0"><channel><item>
          <guid>post-9</guid>
          <title>Playwright timeout fix</title>
          <link>https://blog.example.com/post-9</link>
          <pubDate>Sun, 20 Dec 2026 18:00:00 GMT</pubDate>
          <description>&lt;p&gt;Workaround notes&lt;/p&gt;</description>
        </item></channel></rss>"""
        a_items = parse_feed_xml(atom, "https://status.example.com/history.atom")
        r_items = parse_feed_xml(rss2, "https://blog.example.com/rss.xml")
        self.assertEqual(len(a_items), 1)
        self.assertEqual(a_items[0].url, "https://status.example.com/incidents/1")
        self.assertEqual(len(r_items), 1)
        self.assertEqual(r_items[0].snippet, "Workaround notes")

    def test_statuspage_incidents_and_components(self):
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        def fake_get(url, hdrs, timeout):
            if url.endswith("incidents.json"):
                return 200, json.dumps(
                    {
                        "incidents": [
                            {
                                "id": "inc1",
                                "name": "s.jina.ai partial outage",
                                "status": "investigating",
                                "impact": "major",
                                "created_at": now_iso,
                                "shortlink": "https://stspg.io/abc",
                                "components": [{"name": "s.jina.ai"}],
                                "incident_updates": [{"body": "P99 latency spike 17s"}],
                            }
                        ]
                    }
                )
            if url.endswith("summary.json"):
                return 200, json.dumps(
                    {"components": [{"id": "c1", "name": "Search API", "status": "degraded_performance", "updated_at": now_iso}]}
                )
            return 404, ""

        from voc_radar.config import StatuspageTarget

        items, errs = fetch_statuspages([StatuspageTarget("Jina", "https://status.jina.ai")], getter=fake_get)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 2)
        scored = [classify_and_score(i) for i in items]
        self.assertEqual(scored[0].category, "outage")
        self.assertGreaterEqual(scored[0].urgency, 75)

    def test_everyinfra_optional_extended_dry_and_live(self):
        from voc_radar.config import ExtendedSocialConfig

        ext = ExtendedSocialConfig(
            provider="everyinfra",
            api_key="",
            platforms=["xiaohongshu", "tiktok", "youtube"],
        )
        plan = plan_everyinfra_extended(ext, ["rate limit"])
        self.assertEqual(plan["planned_calls"], 3)
        self.assertAlmostEqual(plan["estimated_total_usd"], round((5.56 + 0.56 + 0.78) / 1000.0, 4), places=4)

        def fake_post(url, payload, headers, timeout):
            self.assertEqual(headers["Authorization"], "Bearer test-key")
            return 200, json.dumps(
                {"data": [{"id": "xhs-1", "title": "Claude rate limit feedback", "url": "https://xhs.test/1", "likes": 11, "comments": 3}]}
            )

        ext_live = ExtendedSocialConfig(provider="everyinfra", api_key="test-key", platforms=["xiaohongshu"])
        items, errs, _ = fetch_everyinfra_extended(ext_live, ["rate limit"], poster=fake_post)
        self.assertEqual(errs, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].platform, "xiaohongshu")


class TestWebhooksEngineCliAndMcp(unittest.TestCase):
    def test_webhook_payloads_and_dispatch(self):
        from voc_radar.config import WebhookConfig

        items = [
            SignalItem(
                source="statuspage",
                platform="statuspage:OpenAI",
                external_id="inc9",
                title="[OpenAI] API 529 overloaded",
                url="https://status.openai.com/inc9",
                category="outage",
                urgency=88,
            )
        ]
        self.assertIn("blocks", build_slack_payload("demo", items))
        self.assertEqual(build_discord_payload("demo", items)["embeds"][0]["color"], 0xDC2626)
        self.assertEqual(build_feishu_payload("demo", items)["msg_type"], "interactive")
        tg = build_telegram_payload("12345", "demo", items)
        self.assertEqual(tg["parse_mode"], "HTML")

        wh = WebhookConfig(
            slack="https://slack.test/1",
            discord="https://discord.test/1",
            feishu="https://feishu.test/1",
            telegram_bot_token="bot123",
            telegram_chat_id="-1001",
        )
        sent: list[str] = []

        def fake_post(url, payload, hdrs, timeout):
            sent.append(url)
            return 200, "ok"

        res = dispatch_webhooks(wh, project="demo", raw_items=items, poster=fake_post)
        self.assertEqual(len(res), 4)
        self.assertTrue(all(r["ok"] for r in res))
        self.assertEqual(len(sent), 4)

    def test_engine_scan_dedup_and_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            cfg_yaml = f"""
project: unit-radar
db_path: {tmp}/radar.db
lookback_hours: 48
keywords: [rate limit]
sources:
  hackernews:
    enabled: true
  reddit:
    enabled: false
  github_issues:
    enabled: false
  rss:
    enabled: false
  statuspages:
    enabled: false
"""
            cfg = parse_config(load_yaml_text(cfg_yaml))

            def fake_get(url, hdrs, timeout):
                return 200, json.dumps(
                    {
                        "hits": [
                            {
                                "objectID": "555",
                                "title": "API 429 rate limit broken",
                                "author": "u1",
                                "created_at": now_iso,
                                "points": 30,
                                "num_comments": 12,
                            }
                        ]
                    }
                )

            r1 = run_scan(cfg, getter=fake_get)
            self.assertEqual(r1["fetched_count"], 1)
            self.assertEqual(r1["new_count"], 1)
            r2 = run_scan(cfg, getter=fake_get)
            self.assertEqual(r2["fetched_count"], 1)
            self.assertEqual(r2["new_count"], 0)

            md = render_markdown_digest(r1["signals"], project="unit-radar", new_count=1)
            self.assertIn("API 429 rate limit broken", md)
            self.assertIn("hackernews:", to_yaml({"hackernews": {"enabled": True}}))

    def test_cli_init_dry_run_and_mcp(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "radar.yaml"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(["init", "--path", str(cfg_path), "--with-gha"])
            self.assertEqual(rc, 0)
            self.assertTrue(cfg_path.exists())
            self.assertTrue((Path(tmp) / ".github/workflows/voc-radar.yml").exists())
            loaded = load_config(cfg_path)
            self.assertEqual(loaded.project, "dev-stack-watch")

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli_main(["scan", "--config", str(cfg_path), "--dry-run", "--json"])
            self.assertEqual(rc2, 0)
            self.assertIn('"dry_run": true', buf2.getvalue())

        init_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "voc-radar")
        list_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tool_names = [t["name"] for t in list_resp["result"]["tools"]]
        self.assertIn("voc_radar_scan", tool_names)
        call_resp = handle_mcp_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "voc_radar_init_config", "arguments": {}},
            }
        )
        self.assertIn("sources:", call_resp["result"]["content"][0]["text"])

    def test_google_cse_sunset_preset_cli_mcp_and_scoring(self):
        cfg = parse_config(load_yaml_text(get_preset_yaml("google-cse-sunset")))
        self.assertEqual(cfg.project, "google-cse-sunset-radar")
        self.assertIn("customsearch.googleapis.com", cfg.keywords)
        self.assertTrue(any("Custom Search JSON API" in q for q in cfg.github_queries))
        self.assertEqual(get_preset_yaml("google-cse-sunset"), GOOGLE_CSE_SUNSET_YAML)

        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "cse.yaml"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cli_main(["init", "--preset", "google-cse-sunset", "--path", str(cfg_path)])
            self.assertEqual(rc, 0)
            self.assertEqual(load_config(cfg_path).project, "google-cse-sunset-radar")

            # Zero-config scan works without creating radar.yaml in cwd
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = cli_main(["scan", "--preset", "google-cse-sunset", "--dry-run", "--json"])
            self.assertEqual(rc2, 0)
            data = json.loads(buf2.getvalue())
            self.assertTrue(data["dry_run"])
            self.assertEqual(data["project"], "google-cse-sunset-radar")

        mcp_preset = handle_mcp_request(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "voc_radar_init_config", "arguments": {"preset": "google-cse-sunset"}},
            }
        )
        self.assertIn("google-cse-sunset-radar", mcp_preset["result"]["content"][0]["text"])

        now = datetime.now(timezone.utc)
        now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        gone_item = classify_and_score(
            SignalItem(
                source="github_issues",
                platform="github:org/app",
                external_id="410-1",
                title="Firecrawl /v1/scrape 410 ENDPOINT_REMOVED",
                url="https://github.com/org/app/issues/1",
                published_at=now_iso,
            ),
            now=now,
        )
        self.assertEqual(gone_item.category, "bug_error")
        maint_item = classify_and_score(
            SignalItem(
                source="rss",
                platform="rss:status.iproyal.com",
                external_id="maint-1",
                title="Extended maintenance – ISP proxies in Germany and Japan",
                url="https://status.iproyal.com/incidents/5r7z97fkq18x",
                published_at=now_iso,
            ),
            now=now,
        )
        self.assertEqual(maint_item.category, "outage")


if __name__ == "__main__":
    unittest.main()
