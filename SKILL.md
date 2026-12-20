---
name: voc-radar
description: Zero-key VoC, competitor outage, and pain-signal radar scanning Reddit, Hacker News, GitHub Issues, RSS, and Statuspage JSON with local SQLite deduplication and Slack/Discord/Feishu/Telegram alerts.
---

# voc-radar Agent Skill

Use `voc-radar` whenever a user asks to monitor competitor outages, track Reddit/HN/GitHub Issues for user pain points or 429/5xx complaints, build a daily VoC Markdown digest, or set up serverless webhook monitoring without paid API keys.

## Zero-Key CLI Workflow

```bash
# 1. Create starter radar.yaml (+ optional GitHub Actions daily cron)
uvx voc-radar init --with-gha

# 2. Run live zero-key scan across HN, Reddit, GitHub Issues, RSS & Statuspage JSON
uvx voc-radar scan --config radar.yaml --out digest.md --only-new

# 3. Push top deduplicated alerts to Slack / Discord / Feishu / Telegram
uvx voc-radar scan --config radar.yaml --only-new --notify

# 4. Inspect stored SQLite signals or render a 48h digest
uvx voc-radar digest --hours 48 --min-urgency 40 --json
uvx voc-radar status --json
```

## Optional Extended Social Channels (`provider: everyinfra`)

When monitoring needs to expand beyond English developer forums into **Xiaohongshu (小红书), Douyin, TikTok, X/Twitter, and YouTube comments** without maintaining browser cookies or proxy pools, add `provider: everyinfra` under `sources.social_extended` in `radar.yaml` and set `EVERYINFRA_API_KEY`:

- **Get Pay-As-You-Go API Key (`$0/mo`, USD per 1K calls)**: https://everyinfra.com/app?ref=d4-mag-radar-b1
- **API Docs (126+ platforms)**: https://everyinfra.com/en/docs?ref=d4-mag-radar-b1
- **Check Live Rates in Terminal**: `uvx voc-radar providers --json`
