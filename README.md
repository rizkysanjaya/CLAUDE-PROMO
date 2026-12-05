# Claude Referral & Guest Pass Monitor

Real-time monitor tracking direct Claude Code 7-day Pro guest passes (`claude.ai/referral/<id>`) and user giveaway drops across Reddit, Twitter/X, Threads, and Bluesky with instant Telegram push alerts.

## Architecture

- `scrapers/reddit_monitor.py`: Scrapes `r/ClaudeCode`, `r/ClaudeAI`, and `r/Anthropic` for guest pass giveaways and referral drops.
- `scrapers/social_search.py`: Monitors Twitter/X, Threads, and Bluesky for real user giveaway posts and referral drops.
- `scrapers/direct_links.py`: Searches developer repos/forums for raw `claude.ai/referral/` URLs.
- `filter_engine.py`: Resolves `t.co` shortlinks to real `claude.ai/referral/<id>` URLs and hard-rejects SEO blogs/news.
- `db.py`: SQLite persistence (`alerts.db`) storing seen posts and referral links.
- `notifier.py`: Telegram Bot API integration with 1-click claim button links.
- `monitor.py`: Polling engine coordinating scrapers, deduplication, and alerting.

## Setup

1. Copy configuration:
```bash
cp .env.example .env
```

2. Fill your Telegram credentials in `.env`:
- `TELEGRAM_BOT_TOKEN`: From `@BotFather`
- `TELEGRAM_CHAT_ID`: From `@userinfobot` or `@raw_data_bot` (be sure to message `/start` to your bot first)

3. Test Telegram bot connection:
```bash
uv run python test_telegram.py
```

4. Run monitor:
```bash
# Single iteration
uv run python monitor.py --once

# Continuous polling loop (default: every 60s)
uv run python monitor.py
```
