---
name: competitor-outage-monitor
description: 100% free, zero-API-key competitor outage & degradation monitor combining official Statuspage JSON feeds, GitHub Issues, and Reddit/HN incident reports with Slack/Discord/Telegram alerts.
---
# `competitor-outage-monitor` (via `voc-radar`)

Track competitor API downtime, 429 spikes, and Statuspage incidents automatically via GitHub Actions cron (`voc-radar init --with-gha`):

```bash
uvx voc-radar scan --config voc-radar.yaml --min-score 2
```
