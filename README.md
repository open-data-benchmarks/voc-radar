<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/open-data-benchmarks/voc-radar/main/assets/banner-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/open-data-benchmarks/voc-radar/main/assets/banner-light.png" />
    <img alt="voc-radar — Catch Pain Signals Across HN & GitHub" src="https://raw.githubusercontent.com/open-data-benchmarks/voc-radar/main/assets/banner-light.png" width="100%" />
  </picture>
</p>

# voc-radar

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-%3E%3D3.10-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0_runtime-success.svg)](#features)
[![CI](https://github.com/open-data-benchmarks/voc-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/open-data-benchmarks/voc-radar/actions/workflows/ci.yml)

A terminal-first, **zero-API-key VoC, outage & pain-signal radar** for indie founders, DevRel teams, and AI agents — declare one `radar.yaml`, scan **Reddit, Hacker News, GitHub Issues, RSS/Atom, and Statuspage JSON**, deduplicate locally in SQLite, generate Markdown daily briefings, and push alerts to **Slack, Discord, Feishu (Lark), and Telegram**. Install: `uv tool install voc-radar`.

<table>
  <tr>
    <td width="252" valign="middle">
      <a href="https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/everyinfra-logo-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/everyinfra-logo-light.png"><img src="assets/everyinfra-logo-light.png" width="240" alt="EveryInfra"></picture></a>
    </td>
    <td valign="middle"><b>Sponsored by <a href="https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en">EveryInfra</a></b> — Need to extend <code>voc-radar</code> to <b>Xiaohongshu (小红书), Douyin, TikTok, X/Twitter, and YouTube comments</b> without proxy pools or personal browser cookies? Add one line (<code>provider: everyinfra</code>) in <code>radar.yaml</code> to access 139 platforms via one pay-as-you-go USD API &amp; MCP (<code>$0/mo</code> subscription, from <code>$0.56/1K</code> calls).</td>
  </tr>
</table>

**English** · [中文文档](./README.zh-CN.md) · [Sample Live Digest](./examples/sample_digest.md) · [Google CSE Sunset Preset](./examples/google_cse_sunset_digest.md) · [Agent Skills (4 skills)](./skills/voc-radar/SKILL.md)

<p align="center">
  <img src="assets/hero-demo.gif" alt="voc-radar terminal demo" width="840" />
</p>


<!-- meka-ux-1click -->
### 1-Click MCP Install & Instant Preview

<p>
  <a href="https://cursor.com/en/install-mcp?name=voc-radar&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJ2b2MtcmFkYXIiLCJtY3AiXX0="><img src="https://img.shields.io/badge/Install%20MCP-Cursor-000000?style=for-the-badge&logo=cursor&logoColor=white" alt="Install in Cursor"></a>
  <a href="https://vscode.dev/redirect/mcp/install?name=voc-radar&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22voc-radar%22%2C%22mcp%22%5D%7D"><img src="https://img.shields.io/badge/Install%20MCP-VS%20Code-007ACC?style=for-the-badge&logo=visualstudiocode&logoColor=white" alt="Install in VS Code"></a>
  <a href="https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en"><img src="https://img.shields.io/badge/Cloud%20Scale%20(139%20Platforms)-%240%2Fmo%20Key-2EA043?style=for-the-badge" alt="Get Pay-as-You-Go Key"></a>
</p>

```text
$ uvx voc-radar scan --demo
# VoC & Outage Digest (HN · Reddit · GitHub · Statuspages)
- [HIGH 92] SerpApi eBay engine HTTP 503 outage ...
```
<!-- /meka-ux-1click -->

## Why `voc-radar`?

Paid social listening suites charge `$99–$499/mo`, while self-hosted web dashboards add database servers, auth tables, and setup friction when all you want is a reliable daily signal pipeline in CI or an AI coding agent.

| Feature | Paid SaaS (`$99–$499/mo`) | `voc-radar` (MIT) |
|---|---|---|
| API Keys for Reddit, HN, GitHub, RSS & Statuspages | Account + Billing | **Zero API keys ($0 forever)** |
| Python runtime dependencies | Heavy stack / Docker | **0 third-party deps (Python 3.10+ stdlib)** |
| Reddit 403/429 handling on cloud/CI IPs | Often fails or pricey proxy | **Auto-fallback: JSON → RSS → Arctic Shift mirror** |
| GitHub Actions serverless daily cron | Manual integration | **`voc-radar init --with-gha` included** |
| Local deduplication | Cloud vendor lock-in | **Local SQLite WAL (`voc_radar.db`)** |
| Native webhooks | Slack / Email upsell | **Slack · Discord · Feishu (Lark) · Telegram** |
| AI Agent integration | Limited | **Bundled `SKILL.md` + stdio MCP server (`voc-radar mcp`)** |

## Features

- **5 Zero-Key Open Sources**: Hacker News Algolia (`story`, `ask_hn`, `show_hn`), Reddit (`search.json` / subreddit `.rss` / Arctic Shift automatic mirror), GitHub Issues Search (`in:title,body` scoped to prevent `/issues/<num>` false hits), RSS 2.0 & Atom XML feeds, and Statuspage v2 (`incidents.json` + component `summary.json`).
- **Zero-LLM Pain Classifier & Urgency Score (`0–100`)**: Categorizes incoming items into `outage`, `rate_limit`, `pricing_hike`, `migration_intent`, `bug_error`, and `mention` weighted by freshness and engagement.
- **SQLite WAL Deduplication**: Repeated cron runs only emit **net-new** signals (`--only-new`) while refreshing comment/upvote metrics on previously indexed threads.
- **Structured CLI & Agent Ergonomics**: Supports `--md`, `--json`, `--jsonl`, and `--yaml` across every command, plus zero-dependency JSON-RPC 2.0 stdio MCP (`voc-radar mcp`).

## 30-Second Quickstart

```bash
# Run without permanent install
uvx voc-radar init --with-gha
uvx voc-radar scan --config radar.yaml --out digest.md --only-new

# Or install globally
uv tool install voc-radar
# or: pip install voc-radar
```

See real live output from running `voc-radar scan` across all 5 zero-key sources in [`examples/sample_digest.md`](./examples/sample_digest.md) (`83` deduplicated signals across `statuspage`, `hackernews`, `github_issues`, `rss`, and `reddit` in one pass, `0` errors), plus a dedicated [`examples/google_cse_sunset_radar.yaml`](./examples/google_cse_sunset_radar.yaml) preset & live capture in [`examples/google_cse_sunset_digest.md`](./examples/google_cse_sunset_digest.md) (`135` signals tracking the `2027-01-01` Google Custom Search JSON API sunset, Firecrawl `/v1` removals, and scraping API outages).

### Zero-Config Preset: Google Custom Search JSON API (`2027-01-01` Sunset) Tracker

Track `customsearch.googleapis.com` deprecations, SERP API disruptions, and scraping migration threads without even creating a `radar.yaml` first:

```bash
# Run immediately in any directory (zero config file required)
uvx voc-radar scan --preset google-cse-sunset --only-new --md

# Or write the starter preset YAML + GitHub Actions daily cron
uvx voc-radar init --preset google-cse-sunset --with-gha
```

### Common CLI Commands

```bash
# Validate config & inspect optional extended USD cost without making HTTP requests
voc-radar scan --config radar.yaml --dry-run --json

# Scan, store only new alerts, and push Slack / Discord / Feishu / Telegram cards
voc-radar scan --config radar.yaml --only-new --notify

# Render a 48h high-urgency digest from existing SQLite history
voc-radar digest --db voc_radar.db --hours 48 --min-urgency 40 --md

# Inspect DB statistics & last run health
voc-radar status --json

# List zero-key sources and optional extended rates
voc-radar providers --json
```

## Serverless Daily Cron (GitHub Actions)

`voc-radar init --with-gha` creates [`.github/workflows/voc-radar.yml`](./.github/workflows/voc-radar-cron.yml.example) automatically. Set any combination of repository secrets (`SLACK_WEBHOOK_URL`, `DISCORD_WEBHOOK_URL`, `FEISHU_WEBHOOK_URL`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`) and get daily deduplicated VoC & competitor outage briefings for `$0/mo`.

## AI Agent Integration (`SKILL.md` + MCP)

Give Claude Code, Cursor, Codex, or Gemini CLI direct access to `voc-radar`:

```bash
# Install Agent Skill directly
npx skills add open-data-benchmarks/voc-radar

# Register stdio MCP server in Claude Code
claude mcp add voc-radar -- uvx voc-radar mcp
```

Exposed read-safe MCP tools:
- `voc_radar_init_config` — Return starter `radar.yaml` template
- `voc_radar_scan` — Execute live or `--dry-run` scan into SQLite
- `voc_radar_digest` — Render Markdown or JSON digest from SQLite
- `voc_radar_status` — Inspect signal counts, categories & last run status

## Optional: One-Line Social Extension (`Xiaohongshu · Douyin · TikTok · X · YouTube`)

When you want to track user complaints or brand sentiment on **Xiaohongshu (小红书), Douyin, TikTok, X/Twitter, or YouTube comments** inside the exact same `radar.yaml` digest without maintaining browser cookies or residential proxies, uncomment `social_extended` in [`radar.example.yaml`](./radar.example.yaml):

```yaml
  social_extended:
    provider: everyinfra
    api_key: ${EVERYINFRA_API_KEY}
    platforms:
      - xiaohongshu
      - douyin
      - tiktok
      - twitter
      - youtube
```

Pay-as-you-go USD rates (`$0/mo` subscription, zero idle seat fee):
- **TikTok** search / comments: `$0.56 / 1K` calls
- **YouTube** search: `$0.78 / 1K` · comments & transcripts: `$0.56 / 1K` calls
- **X / Twitter** search: `$0.79 / 1K` · comments: `$0.56 / 1K` calls
- **Xiaohongshu (小红书)** search / comments: `$5.56 / 1K` calls
- **Douyin** comments: `$0.56 / 1K` · video search: `$8.33 / 1K` calls

→ **[Get an EveryInfra API Key (`/app`)](https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en)** · **[API Documentation](https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en)**

## Architecture

<p align="center">
  <img src="assets/architecture.svg" alt="voc-radar architecture" width="840" />
</p>

## Development & Tests

```bash
python3 -m unittest discover -s tests -v
```

## Security & License

See [SECURITY.md](./SECURITY.md). Released under the [MIT License](./LICENSE).

<!-- d2-g1-benchmarks-2026-12-23:start -->
## Live Production Benchmarks & Guides (2026)

Verified against EveryInfra's live catalog (**156 platforms / 1,595 data capabilities · 17 AI search tools**, pay-as-you-go USD from `$0.56/1K`, `$0/mo` subscription — [open `/app`](https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en)):

- [twscrape Twitter/X API Alternative & Rate-Limit Failover Guide](https://everyinfra.com/en/blog/twscrape-twitter-x-api-alternative?ref=d4-mag-radar-b1)
- [AI Search Citations Across 6 Engines: 100-Prompt Empirical Study](https://everyinfra.com/en/blog/ai-search-citations-6-engines-100-prompts-study?ref=d4-mag-radar-b1)
- [Indeed Jobs API & Etsy Product API Alternatives](https://everyinfra.com/en/blog/indeed-jobs-api-etsy-product-api-alternatives?ref=d4-mag-radar-b1)
<!-- d2-g1-benchmarks-2026-12-23:end -->

<!-- mcp-name: io.github.open-data-benchmarks/voc-radar -->
