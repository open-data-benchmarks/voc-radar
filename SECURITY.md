# Security Policy

- `voc-radar` stores all fetched public signals locally in SQLite (`voc_radar.db`) with zero telemetry and zero mandatory credentials.
- Webhook URLs (`SLACK_WEBHOOK_URL`, `DISCORD_WEBHOOK_URL`, `FEISHU_WEBHOOK_URL`, `TELEGRAM_BOT_TOKEN`) and optional API keys (`GITHUB_TOKEN`, `EVERYINFRA_API_KEY`) are expanded at runtime from environment variables and never persisted to SQLite.
- Report security issues via GitHub Issues on `open-data-benchmarks/voc-radar`.
