# `dev-stack-watch` Daily VoC & Error Radar

- **Generated**: `2026-12-20 18:58 UTC`
- **Total Signals**: `83` (`83` net-new)
- **Categories**: `outage`=33, `mention`=30, `rate_limit`=11, `bug_error`=9
- **Sources**: `github_issues`=20, `rss`=20, `statuspage`=19, `hackernews`=12, `reddit`=12

## Statuspage Incidents & Degradations

| Urgency | Vendor / Title | Published | Summary | Link |
|---:|---|---|---|---|
| `67` | [OpenAI] Elevated errors and latency across several APIs | `2026-12-20T01:03` | Status: resolved \| Impact: major — All affected services are operating normally again. We’re sorry for the disruption, a | [status](https://status.openai.com) |
| `65` | [Cloudflare] Component degraded: North America (partial_outage) | `2026-12-14T14:24` | Live component state `partial_outage` detected on https://www.cloudflarestatus.com/api/v2/summary.json. | [status](https://www.cloudflarestatus.com) |
| `64` | [Cloudflare] Incorrect geo location for some Cloudflare WARP users | `2026-12-18T07:25` | Status: investigating \| Impact: minor — Components: WARP — Cloudflare is investigating issues with customers using Cloud | [status](https://www.cloudflarestatus.com/incidents/qknwl1v68721) |
| `64` | [Cloudflare] Component degraded: Cloudflare Sites and Services (degraded_performance) | `2026-12-19T15:48` | Live component state `degraded_performance` detected on https://www.cloudflarestatus.com/api/v2/summary.json. | [status](https://www.cloudflarestatus.com) |
| `63` | [Jina] Partial outage: s.jina.ai | `2026-12-20T18:00` | Status: resolved \| Impact: minor — Components: s.jina.ai — Service has recovered. Error rate: 0.00% | [status](https://stspg.io/grwh9dwshxjw) |
| `52` | [Cloudflare] Network Performance Issues in São Paulo, Brazil | `2026-12-19T19:35` | Status: resolved \| Impact: minor — Components: São Paulo, Brazil - (GRU) — This incident has been resolved. | [status](https://www.cloudflarestatus.com/incidents/1se6byabmz0c) |
| `46` | [OpenAI] Issues with Codex reviews, ChatGPT Automations, and API webhooks | `2026-12-18T19:57` | Status: resolved \| Impact: minor — We’ve resolved the service disruption affecting Codex pull request reviews on GitHub, | [status](https://status.openai.com) |
| `46` | [OpenAI] Elevated errors across ChatGPT plans (Plus, Pro, Business, Team) | `2026-12-18T16:21` | Status: resolved \| Impact: minor — ChatGPT conversations are operating normally again. We’re sorry for the disruption, a | [status](https://status.openai.com) |
| `46` | [GitHub] Incident with GitHub services | `2026-12-18T20:30` | Status: resolved \| Impact: none — On December 18, starting around 19:55 UTC, some users may have encountered errors when | [status](https://stspg.io/jt93n27lr5hb) |
| `46` | [Jina] Degraded performance: jina-clip-v2 | `2026-12-18T23:20` | Status: resolved \| Impact: minor — Components: jina-clip-v2 — Service has recovered. Error rate: 0.00% | [status](https://stspg.io/5wwfx6lm6y1l) |
| `46` | [Jina] Degraded performance: jina-reranker-v2-base-multilingual | `2026-12-18T17:30` | Status: resolved \| Impact: minor — Components: jina-reranker-v2-base-multilingual — Service has recovered. Error rate: 0 | [status](https://stspg.io/82sl2wqb97g9) |
| `46` | [Jina] Degraded performance: s.jina.ai | `2026-12-18T11:20` | Status: resolved \| Impact: minor — Components: s.jina.ai — Service has recovered. Error rate: 0.00% | [status](https://stspg.io/xqxw765mvhqv) |
| `46` | [Jina] Degraded performance: s.jina.ai | `2026-12-18T09:50` | Status: resolved \| Impact: minor — Components: s.jina.ai — Service has recovered. Error rate: 0.00% | [status](https://stspg.io/rgbmr2ytll9q) |
| `46` | [Jina] Degraded performance: jina-clip-v2 | `2026-12-17T23:20` | Status: resolved \| Impact: minor — Components: jina-clip-v2 — Service has recovered. Error rate: 0.00% | [status](https://stspg.io/6jpmp0wc2zvl) |
| `46` | [Jina] Degraded performance: jina-clip-v2 | `2026-12-17T20:30` | Status: resolved \| Impact: minor — Components: jina-clip-v2 — Service has recovered. Error rate: 0.00% | [status](https://stspg.io/9qzf1dfblby3) |

## Top Developer Pain & Discussion Signals

| Urgency | Category | Source | Title | Engagement | Link |
|---:|---|---|---|---|---|
| `59` | `bug_error` | `github:dosxnjos/playwright` | Timeouts são o maior motivo de erro do Playwright MCP (279 de 629 em 30 dias) | `58c / 0p` | [open](https://github.com/dosxnjos/playwright/issues/7) |
| `59` | `outage` | `hackernews` | Ask HN: Freshbooks Outage, and Alternatives | `7c / 4p` | [open](https://news.ycombinator.com/item?id=50955234) |
| `59` | `outage` | `hackernews` | Microsoft's latest outage is mostly over | `0c / 2p` | [open](https://news.ycombinator.com/item?id=50969230) |
| `57` | `rate_limit` | `github:nettee/beacon` | [beacon-triage] amr-galaxie run_af2a21e8 runtime_exit_failed (xAI 429 rate limit) | `4c / 0p` | [open](https://github.com/nettee/beacon/issues/304) |
| `55` | `rate_limit` | `github:kubeflow/pipelines` | [aw] AI issue quality analyzer: hit engine rate limit (HTTP 429) | `1c / 0p` | [open](https://github.com/kubeflow/pipelines/issues/15759) |
| `55` | `rate_limit` | `github:github/gh-aw` | [aw] Daily Go Test Parallelizer: hit engine rate limit (HTTP 429) | `0c / 0p` | [open](https://github.com/github/gh-aw/issues/90857) |
| `55` | `rate_limit` | `github:octopusden/octopus-components-registry-service` | CI: build fails when Maven Central rate-limits the plugin download (HTTP 429) | `0c / 0p` | [open](https://github.com/octopusden/octopus-components-registry-service/issues/624) |
| `55` | `rate_limit` | `github:Adithya-Meda/ekofuse-microservices` | [aw] SDLC Enterprise GHAS Loop Agent hit engine rate limit (HTTP 429) | `0c / 0p` | [open](https://github.com/Adithya-Meda/ekofuse-microservices/issues/28) |
| `55` | `rate_limit` | `github:stefank97/ustp-cicd-ws2026` | [aw] Daily Tetris Development: hit engine rate limit (HTTP 429) | `0c / 0p` | [open](https://github.com/stefank97/ustp-cicd-ws2026/issues/34) |
| `53` | `outage` | `hackernews` | Outages Aren't Going Down | `0c / 3p` | [open](https://news.ycombinator.com/item?id=50954536) |
| `53` | `outage` | `hackernews` | Observing BGP during an RPKI outage | `0c / 2p` | [open](https://news.ycombinator.com/item?id=50953830) |
| `53` | `outage` | `hackernews` | Moneris Outage | `0c / 2p` | [open](https://news.ycombinator.com/item?id=50945138) |
| `53` | `outage` | `rss:www.githubstatus.com` | Disruption with some GitHub services due to Docker outage | `0c / 0p` | [open](https://www.githubstatus.com/incidents/d3qyz0m9fr1n) |
| `51` | `rate_limit` | `github:github/gh-aw` | [aw] Daily Go Test Parallelizer: hit engine rate limit (HTTP 429) | `1c / 0p` | [open](https://github.com/github/gh-aw/issues/90636) |
| `51` | `rate_limit` | `github:deface-design/ustp-cicd-ws2026` | [aw] Daily Tetris Agent: hit engine rate limit (HTTP 429) | `1c / 0p` | [open](https://github.com/deface-design/ustp-cicd-ws2026/issues/23) |
| `51` | `rate_limit` | `github:backstage/backstage` | [aw] Documentation Updater: hit engine rate limit (HTTP 429) | `1c / 0p` | [open](https://github.com/backstage/backstage/issues/37677) |
| `51` | `rate_limit` | `github:github/gh-aw` | [aw] Daily Go Test Parallelizer: hit engine rate limit (HTTP 429) | `0c / 0p` | [open](https://github.com/github/gh-aw/issues/90807) |
| `46` | `outage` | `rss:www.githubstatus.com` | Incident with GitHub services | `0c / 0p` | [open](https://www.githubstatus.com/incidents/clgx3d626whl) |
| `46` | `outage` | `rss:status.openai.com` | Issues with Codex reviews, ChatGPT Automations, and API webhooks | `0c / 0p` | [open](https://status.openai.com//incidents/01MA5BNV2RZZF6BR4WXDGV5ECD) |
| `45` | `bug_error` | `github:agpprastyo/POS-kasir` | test: fix or quarantine flaky CI tests (miniflare sqlite-wal, route-auth-coverage timeout, Playw | `1c / 0p` | [open](https://github.com/agpprastyo/POS-kasir/issues/471) |
| `45` | `rate_limit` | `hackernews` | Show HN: Mmdb files to identify bots and scanners | `0c / 2p` | [open](https://news.ycombinator.com/item?id=50957717) |
| `41` | `bug_error` | `github:dgtlmoon/changedetection.io` | Playwright fetch never completes after net::ERR_HTTP2_PROTOCOL_ERROR — worker stuck forever, sch | `5c / 0p` | [open](https://github.com/dgtlmoon/changedetection.io/issues/4991) |
| `41` | `bug_error` | `github:enekesabel/playwright-lite` | Some timeout errors lack Playwright's API-name prefix | `1c / 0p` | [open](https://github.com/enekesabel/playwright-lite/issues/326) |
| `41` | `bug_error` | `github:enekesabel/playwright-lite` | createPage timeout options apply to the page, where Playwright applies them to the context | `1c / 0p` | [open](https://github.com/enekesabel/playwright-lite/issues/321) |
| `41` | `bug_error` | `github:samline/ticker` | Give each standalone recipe an independent Playwright timeout | `1c / 0p` | [open](https://github.com/samline/ticker/issues/17) |
| `40` | `mention` | `hackernews` | Open-weight models as good as frontier LLMs for diagnosing outages | `1c / 6p` | [open](https://news.ycombinator.com/item?id=50972795) |
| `40` | `mention` | `hackernews` | US power grid giant warns of 2027 blackouts over AI demand | `0c / 6p` | [open](https://news.ycombinator.com/item?id=50968885) |
| `40` | `outage` | `rss:www.githubstatus.com` | Incident with GitHub Services | `0c / 0p` | [open](https://www.githubstatus.com/incidents/0vblkkm11jp4) |
| `40` | `outage` | `rss:www.githubstatus.com` | Incident with Webhooks | `0c / 0p` | [open](https://www.githubstatus.com/incidents/3frb6d8ttxj6) |
| `40` | `outage` | `rss:www.githubstatus.com` | Incident with Copilot | `0c / 0p` | [open](https://www.githubstatus.com/incidents/t1q0vzcsl87y) |
