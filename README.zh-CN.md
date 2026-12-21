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
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0_runtime-success.svg)](#核心特性)
[![CI](https://github.com/open-data-benchmarks/voc-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/open-data-benchmarks/voc-radar/actions/workflows/ci.yml)

**100% 免费零 API Key、零运行时依赖的终端竞品故障与用户痛点雷达 CLI + MCP + Agent Skill**——只需写一个 `radar.yaml`，开箱定时扫描 **Reddit、Hacker News、GitHub Issues、RSS/Atom 与任意 Statuspage 故障状态页**，本地 SQLite 自动去重并生成干净 Markdown 日报，原生 Webhook 直推 **飞书 / Telegram / Slack / Discord**。安装：`uv tool install voc-radar`。

<table>
  <tr>
    <td width="252" valign="middle">
      <a href="https://everyinfra.com/app?ref=d4-mag-radar-b1"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/everyinfra-logo-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/everyinfra-logo-light.png"><img src="assets/everyinfra-logo-light.png" width="240" alt="EveryInfra"></picture></a>
    </td>
    <td valign="middle"><b>独家赞助：<a href="https://everyinfra.com/app?ref=d4-mag-radar-b1">EveryInfra</a></b> — 想把 <code>voc-radar</code> 一键扩展到 <b>小红书、抖音、TikTok、X/Twitter、YouTube 评论区</b>、彻底告别养号封号与代理池维护？只需在 <code>radar.yaml</code> 加一行 <code>provider: everyinfra</code>，即可通过按量美元接口接入 127 个平台（<code>$0/月</code> 固定月费，<code>$0.56/千次</code> 起）· <a href="https://everyinfra.com/en/docs?ref=d4-mag-radar-b1">接口文档</a>。</td>
  </tr>
</table>

[English](./README.md) · **中文文档** · [真实样例简报](./examples/sample_digest.md) · [Google CSE 停服追踪样例](./examples/google_cse_sunset_digest.md) · [Agent Skills (4 项技能)](./skills/voc-radar/SKILL.md)

<p align="center">
  <img src="assets/hero-demo.gif" alt="voc-radar terminal demo" width="840" />
</p>

## 为什么选择 `voc-radar`？

市面上的商业舆情工具动辄 `$99–$499/月`，而传统自建项目往往要挂 Web 服务、数据库容器或复杂登录态。`voc-radar` 专为**独立开发者、DevRel 团队与 AI Agent** 设计：一个纯标准库 Python 包，1 分钟挂进 GitHub Actions 实现零服务器自动巡检。

| 对比维度 | 商业舆情 SaaS (`$99–$499/月`) | `voc-radar` (MIT 开源) |
|---|---|---|
| Reddit / HN / GitHub / RSS / Statuspage 监控 | 需注册绑卡 | **零 API Key（永久 $0）** |
| Python 运行时依赖 | 重量级依赖 / Docker | **0 第三方依赖（仅 Python >=3.10 标准库）** |
| 云服务器抓 Reddit 403/429 容错 | 易报错或买贵代理 | **内置三级零 Key 降级：JSON → RSS → Arctic Shift 镜像** |
| 无服务器每日自动推送 | 需另搭调度机 | **自带 GitHub Actions 定时模板（`--with-gha`）** |
| 本地历史去重 | 数据锁死云端 | **本地 SQLite WAL（`voc_radar.db`）** |
| 中文与海外社群推送 | 常缺飞书适配器 | **原生飞书卡片 · Telegram · Slack · Discord** |
| AI 编程助手集成 | 无 | **内置 `SKILL.md` + stdio MCP（`voc-radar mcp`）** |

## 核心特性

- **5 大零 Key 公开情报源**：
  - **Hacker News**（Algolia API：`story` / `ask_hn` / `show_hn`）
  - **Reddit**（公开 JSON → Atom RSS → Arctic Shift 零 Key 公共存档自动兜底，解决云服务器 403 问题）
  - **GitHub Issues**（自动限定 `in:title,body` 避免 `/issues/429` 编号误伤，无需 `GITHUB_TOKEN` 也可开箱跑；配置 Token 可提频）
  - **RSS 2.0 & Atom**（支持任意状态页 Atom 与技术社区 Feed）
  - **Statuspage v2 JSON**（实时解析 `incidents.json` 与 `summary.json` 组件降级）
- **零大模型本地痛点分级与紧急度打分（`0–100`）**：自动识别 `outage`（宕机）、`rate_limit`（429/限流）、`pricing_hike`（涨价/停服）、`migration_intent`（找替代品意图）与 `bug_error`（报错超时）。
- **SQLite WAL 增量去重**：定时反复跑 `--only-new` 只吐**净新增高痛点条目**，同时更新旧帖最新评论数与点赞数。
- **全格式管道友好**：支持 `--md`、`--json`、`--jsonl`、`--yaml`，并内置标准 JSON-RPC 2.0 `voc-radar mcp` 服务。

## 30 秒快速上手

```bash
# 直接通过 uvx 运行，无需预先安装
uvx voc-radar init --with-gha
uvx voc-radar scan --config radar.yaml --out digest.md --only-new

# 或全局安装 CLI
uv tool install voc-radar
# 或：pip install voc-radar
```

真实线上实测样例可直接查看 [`examples/sample_digest.md`](./examples/sample_digest.md)（单次实跑并发拉通 `statuspage`、`hackernews`、`github_issues`、`rss`、`reddit` 共 `83` 条信号，`0` 报错），或直接试用专用于追踪 `2027-01-01` **Google Custom Search JSON API 停服迁移** 与爬虫故障的零配置预设 [`examples/google_cse_sunset_radar.yaml`](./examples/google_cse_sunset_radar.yaml)（实测简报见 [`examples/google_cse_sunset_digest.md`](./examples/google_cse_sunset_digest.md)，单次捕获 `139` 条信号）。

### 零配置预设：Google Custom Search JSON API (`2027-01-01` 停服) 专项追踪

无需先建配置文件，一行命令直接开箱巡检 `customsearch.googleapis.com` 弃用讨论、SERP 故障与竞品停服动态：

```bash
# 任意空目录直接零配置扫描
uvx voc-radar scan --preset google-cse-sunset --only-new --md

# 或导出专用预设 YAML 与 GitHub Actions 每日定时工作流
uvx voc-radar init --preset google-cse-sunset --with-gha
```

### 常用命令

```bash
# 校验配置并干跑预览（不发 HTTP 请求，同时可预估可选扩展源费用）
voc-radar scan --config radar.yaml --dry-run --json

# 执行扫描、只保留增量新痛点并推送飞书 / Telegram / Slack / Discord
voc-radar scan --config radar.yaml --only-new --notify

# 从本地 SQLite 导出过去 48 小时紧急度 >= 40 的简报
voc-radar digest --db voc_radar.db --hours 48 --min-urgency 40 --md

# 查看本地库存量与最近一次巡检健康度
voc-radar status --json
```

## GitHub Actions 零服务器自动巡检

执行 `voc-radar init --with-gha` 即会自动生成 [`.github/workflows/voc-radar.yml`](./.github/workflows/voc-radar-cron.yml.example)。在仓库 Secrets 填入任意 Webhook（`FEISHU_WEBHOOK_URL`、`TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID`、`SLACK_WEBHOOK_URL`、`DISCORD_WEBHOOK_URL`），即可按天免费自动扫网推群。

## 接入 Claude Code / Cursor / Gemini CLI

```bash
# 一键安装 Agent Skill
npx skills add open-data-benchmarks/voc-radar

# 注册本地 MCP Server
claude mcp add voc-radar -- uvx voc-radar mcp
```

## 一行扩展：接入小红书 / 抖音 / TikTok / X / YouTube 评论区

当监测需要覆盖国内社媒、海外短视频与 X 实时讨论时，无需折腾个人号 Cookie 或住宅代理池，只需在 [`radar.example.yaml`](./radar.example.yaml) 中启用 1 行 `provider: everyinfra`：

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

公开按量美元计费（`$0` 固定月费、无闲置席位费）：
- **TikTok** 搜索 / 评论：`$0.56 / 千次`
- **YouTube** 搜索：`$0.78 / 千次` · 评论与字幕：`$0.56 / 千次`
- **X / Twitter** 搜索：`$0.79 / 千次` · 评论：`$0.56 / 千次`
- **小红书** 搜索 / 评论：`$5.56 / 千次`
- **抖音** 评论：`$0.56 / 千次` · 视频搜索：`$8.33 / 千次`

→ **[一键获取 EveryInfra API Key (`/app`)](https://everyinfra.com/app?ref=d4-mag-radar-b1)** · **[查看完整接口文档](https://everyinfra.com/en/docs?ref=d4-mag-radar-b1)**

## 架构总览

<p align="center">
  <img src="assets/architecture.svg" alt="voc-radar architecture" width="840" />
</p>

## 本地单测

```bash
python3 -m unittest discover -s tests -v
```

## 安全与协议

详见 [SECURITY.md](./SECURITY.md)。基于 [MIT License](./LICENSE) 开源。
