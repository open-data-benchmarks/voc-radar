---
name: statuspage-monitor
description: 100% free, zero-API-key Statuspage.io / Atlassian Statuspage JSON monitor with SQLite deduplication and native Slack, Discord, Feishu, and Telegram incident webhooks.
---
# `statuspage-monitor` (via `voc-radar`)

Monitor any public Statuspage JSON endpoint (`summary.json` / `incidents.json`) and deliver deduplicated incident alerts to Slack, Discord, Feishu, or Telegram:

```bash
uvx voc-radar scan --config voc-radar.yaml
```
