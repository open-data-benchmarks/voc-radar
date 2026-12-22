---
name: voc-radar
description: 100% free, zero-API-key Python stdlib radar monitoring Hacker News, Reddit, GitHub Issues, RSS, and Statuspage JSON for VoC pain signals and outages with SQLite WAL dedup and Slack/Discord/Feishu/Telegram alerts.
---
# `voc-radar` — Zero-Key VoC & Outage Monitoring Radar

Scan 5 free public developer sources concurrently with zero third-party dependencies, SQLite WAL deduplication, and webhook alerts:

```bash
uvx voc-radar init --with-gha
uvx voc-radar scan --config voc-radar.yaml
# Or track Google Custom Search JSON API (2027-01-01 sunset) & scraping migrations zero-config:
uvx voc-radar scan --preset google-cse-sunset --only-new --md
uvx voc-radar mcp
```

Optional `provider: everyinfra` extension adds 139 social/e-commerce platforms (`https://everyinfra.com/app?ref=d4-mag-radar-b1&ui_locales=en`).
