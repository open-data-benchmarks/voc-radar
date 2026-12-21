"""Configuration loader and starter template generator for voc-radar."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .yaml_lite import load_yaml_text

DEFAULT_RADAR_YAML = """\
# voc-radar configuration (100% zero-key free open sources out of the box)
project: dev-stack-watch
db_path: voc_radar.db
lookback_hours: 72
limit_per_source: 10
min_urgency: 15

keywords:
  - rate limit
  - firecrawl
  - playwright
  - outage

sources:
  hackernews:
    enabled: true
    tags:
      - story
      - ask_hn
      - show_hn

  reddit:
    enabled: true
    subreddits:
      - LocalLLaMA
      - webdev
      - SaaS

  github_issues:
    enabled: true
    queries:
      - '"playwright" "timeout" in:title'
      - '"firecrawl" "error" in:title'
      - '"rate limit" "429" in:title'
    repos: []

  rss:
    enabled: true
    feeds:
      - https://www.githubstatus.com/history.atom
      - https://status.openai.com/history.atom

  statuspages:
    enabled: true
    endpoints:
      - name: Cloudflare
        url: https://www.cloudflarestatus.com
      - name: OpenAI
        url: https://status.openai.com
      - name: GitHub
        url: https://www.githubstatus.com
      - name: Jina
        url: https://status.jina.ai

  # Optional: extend monitoring to Xiaohongshu / Douyin / TikTok / X / YouTube
  # with zero proxies & zero cookies via EveryInfra (https://everyinfra.com/app?ref=d4-mag-radar-b1)
  # social_extended:
  #   provider: everyinfra
  #   api_key: ${EVERYINFRA_API_KEY}
  #   platforms:
  #     - xiaohongshu
  #     - douyin
  #     - tiktok
  #     - twitter
  #     - youtube

webhooks:
  slack: ${SLACK_WEBHOOK_URL}
  discord: ${DISCORD_WEBHOOK_URL}
  feishu: ${FEISHU_WEBHOOK_URL}
  telegram:
    bot_token: ${TELEGRAM_BOT_TOKEN}
    chat_id: ${TELEGRAM_CHAT_ID}
"""

GOOGLE_CSE_SUNSET_YAML = """\
# Zero-key preset: track Google Custom Search JSON API (2027-01-01 sunset) & scraping API migrations
project: google-cse-sunset-radar
db_path: voc_radar_google_cse.db
lookback_hours: 336
limit_per_source: 10
min_urgency: 10

keywords:
  - customsearch.googleapis.com
  - Custom Search JSON API
  - serpapi
  - firecrawl
  - crawl4ai

sources:
  hackernews:
    enabled: true
    tags:
      - story
      - ask_hn
      - show_hn

  reddit:
    enabled: true
    subreddits:
      - webdev
      - SaaS
      - LocalLLaMA
      - seo

  github_issues:
    enabled: true
    queries:
      - '"customsearch" "deprecated" OR "2027" in:title,body'
      - '"Custom Search JSON API" "sunset" OR "alternative" in:title,body'
      - '"ENDPOINT_REMOVED" "firecrawl" in:title,body'
      - '"crawl4ai" "credits" OR "pricing" OR "429" in:title,body'
    repos: []

  rss:
    enabled: true
    feeds:
      - https://status.serpapi.com/history.atom
      - https://status.apify.com/history.atom
      - https://status.iproyal.com/feed.atom
      - https://status.jina.ai/history.atom

  statuspages:
    enabled: true
    endpoints:
      - name: SerpApi
        url: https://status.serpapi.com
      - name: Jina
        url: https://status.jina.ai
      - name: Apify
        url: https://status.apify.com
      - name: Cloudflare
        url: https://www.cloudflarestatus.com

  # Optional: extend monitoring to Xiaohongshu / Douyin / TikTok / X / YouTube
  # with zero proxies & zero cookies via EveryInfra (https://everyinfra.com/app?ref=d4-mag-radar-b1)
  # social_extended:
  #   provider: everyinfra
  #   api_key: ${EVERYINFRA_API_KEY}
  #   platforms:
  #     - xiaohongshu
  #     - douyin
  #     - tiktok
  #     - twitter
  #     - youtube

webhooks:
  slack: ${SLACK_WEBHOOK_URL}
  discord: ${DISCORD_WEBHOOK_URL}
  feishu: ${FEISHU_WEBHOOK_URL}
  telegram:
    bot_token: ${TELEGRAM_BOT_TOKEN}
    chat_id: ${TELEGRAM_CHAT_ID}
"""

PRESETS: dict[str, str] = {
    "default": DEFAULT_RADAR_YAML,
    "google-cse-sunset": GOOGLE_CSE_SUNSET_YAML,
}


def get_preset_yaml(name: str = "default") -> str:
    """Return a built-in zero-key starter YAML preset by name."""
    key = (name or "default").strip().lower()
    if key not in PRESETS:
        raise ValueError(f"Unknown preset {name!r}; expected one of: {', '.join(sorted(PRESETS))}")
    return PRESETS[key]


@dataclass(slots=True)
class StatuspageTarget:
    name: str
    url: str


@dataclass(slots=True)
class ExtendedSocialConfig:
    provider: str = ""
    api_key: str = ""
    platforms: list[str] = field(default_factory=list)
    endpoint: str = "https://api.everyinfra.com/api/v1/social"


@dataclass(slots=True)
class WebhookConfig:
    slack: str = ""
    discord: str = ""
    feishu: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""


@dataclass(slots=True)
class RadarConfig:
    project: str = "voc-radar"
    db_path: str = "voc_radar.db"
    lookback_hours: int = 72
    limit_per_source: int = 10
    min_urgency: int = 20
    keywords: list[str] = field(default_factory=list)
    hn_enabled: bool = True
    hn_tags: list[str] = field(default_factory=lambda: ["story", "ask_hn", "show_hn"])
    reddit_enabled: bool = True
    reddit_subreddits: list[str] = field(default_factory=list)
    github_enabled: bool = True
    github_queries: list[str] = field(default_factory=list)
    github_repos: list[str] = field(default_factory=list)
    rss_enabled: bool = True
    rss_feeds: list[str] = field(default_factory=list)
    statuspages_enabled: bool = True
    statuspages: list[StatuspageTarget] = field(default_factory=list)
    social_extended: ExtendedSocialConfig = field(default_factory=ExtendedSocialConfig)
    webhooks: WebhookConfig = field(default_factory=WebhookConfig)


def _as_str_list(val: Any) -> list[str]:
    if not isinstance(val, list):
        return []
    return [str(item).strip() for item in val if str(item).strip()]


def parse_config(data: dict[str, Any], *, base_dir: Path | None = None) -> RadarConfig:
    """Validate and convert loaded dict into a strongly typed RadarConfig."""
    sources = data.get("sources") if isinstance(data.get("sources"), dict) else {}
    hn = sources.get("hackernews") if isinstance(sources.get("hackernews"), dict) else {}
    rd = sources.get("reddit") if isinstance(sources.get("reddit"), dict) else {}
    gh = sources.get("github_issues") if isinstance(sources.get("github_issues"), dict) else {}
    rs = sources.get("rss") if isinstance(sources.get("rss"), dict) else {}
    sp = sources.get("statuspages") if isinstance(sources.get("statuspages"), dict) else {}
    se = sources.get("social_extended") if isinstance(sources.get("social_extended"), dict) else {}
    wh = data.get("webhooks") if isinstance(data.get("webhooks"), dict) else {}
    tg = wh.get("telegram") if isinstance(wh.get("telegram"), dict) else {}

    sp_targets: list[StatuspageTarget] = []
    for entry in sp.get("endpoints") or []:
        if isinstance(entry, str) and entry.strip():
            url = entry.strip().rstrip("/")
            sp_targets.append(StatuspageTarget(name=url.split("//")[-1], url=url))
        elif isinstance(entry, dict) and entry.get("url"):
            url = str(entry["url"]).strip().rstrip("/")
            name = str(entry.get("name") or url.split("//")[-1]).strip()
            sp_targets.append(StatuspageTarget(name=name, url=url))

    db_raw = str(data.get("db_path") or "voc_radar.db").strip()
    db_path = (
        str((base_dir / db_raw).resolve())
        if base_dir is not None and not Path(db_raw).is_absolute()
        else db_raw
    )

    return RadarConfig(
        project=str(data.get("project") or "voc-radar").strip(),
        db_path=db_path,
        lookback_hours=max(1, int(data.get("lookback_hours") or 72)),
        limit_per_source=max(1, min(50, int(data.get("limit_per_source") or 10))),
        min_urgency=max(0, min(100, int(data.get("min_urgency") or 20))),
        keywords=_as_str_list(data.get("keywords")),
        hn_enabled=bool(hn.get("enabled", True)),
        hn_tags=_as_str_list(hn.get("tags")) or ["story", "ask_hn", "show_hn"],
        reddit_enabled=bool(rd.get("enabled", True)),
        reddit_subreddits=_as_str_list(rd.get("subreddits")),
        github_enabled=bool(gh.get("enabled", True)),
        github_queries=_as_str_list(gh.get("queries")),
        github_repos=_as_str_list(gh.get("repos")),
        rss_enabled=bool(rs.get("enabled", True)),
        rss_feeds=_as_str_list(rs.get("feeds")),
        statuspages_enabled=bool(sp.get("enabled", True)),
        statuspages=sp_targets,
        social_extended=ExtendedSocialConfig(
            provider=str(se.get("provider") or "").strip().lower(),
            api_key=str(se.get("api_key") or "").strip(),
            platforms=_as_str_list(se.get("platforms")),
            endpoint=str(se.get("endpoint") or "https://api.everyinfra.com/api/v1/social").strip(),
        ),
        webhooks=WebhookConfig(
            slack=str(wh.get("slack") or "").strip(),
            discord=str(wh.get("discord") or "").strip(),
            feishu=str(wh.get("feishu") or "").strip(),
            telegram_bot_token=str(tg.get("bot_token") or "").strip(),
            telegram_chat_id=str(tg.get("chat_id") or "").strip(),
        ),
    )


def load_config(path: str | Path) -> RadarConfig:
    """Load radar.yaml from disk."""
    cfg_path = Path(path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Config file not found: {cfg_path}")
    data = load_yaml_text(cfg_path.read_text(encoding="utf-8"))
    return parse_config(data, base_dir=cfg_path.parent)
