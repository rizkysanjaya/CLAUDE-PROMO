import argparse
import sys
import time
from datetime import datetime

from config import POLL_INTERVAL, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from db import init_db, is_seen, mark_seen, is_referral_link_seen, mark_referral_link_seen
from notifier import send_referral_alert
from scrapers.reddit_monitor import fetch_reddit_referrals
from scrapers.social_search import fetch_social_referrals
from scrapers.direct_links import fetch_direct_referral_links

def run_pipeline() -> int:
    new_alerts_count = 0
    scrapers = [
        ("Reddit", fetch_reddit_referrals),
        ("Social (Twitter / Threads / Bluesky)", fetch_social_referrals),
        ("Direct Referral Links", fetch_direct_referral_links),
    ]

    for source_name, fetcher_fn in scrapers:
        try:
            items = fetcher_fn()
        except Exception as err:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] [{source_name}] Error: {err}")
            continue

        for item in items:
            alert_id = item["id"]
            if is_seen(alert_id):
                continue

            validated = item.get("validated", {})
            direct_urls = validated.get("referral_urls", [])

            # If it's a direct referral link that has already been alerted, skip duplicate spam
            if direct_urls and all(is_referral_link_seen(u) for u in direct_urls):
                mark_seen(alert_id, item["source"], item["title"], item["url"])
                continue

            # Persist first to prevent duplicate alerts on retry
            mark_seen(alert_id, item["source"], item["title"], item["url"])
            for u in direct_urls:
                mark_referral_link_seen(u)

            new_alerts_count += 1

            print(f"[{datetime.now().strftime('%H:%M:%S')}] [NEW REFERRAL DROP] [{item['source']}] {item['title']}")
            if direct_urls:
                print(f"  ⚡ CLAIM LINK: {direct_urls[0]}")

            if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
                send_referral_alert(
                    source=item["source"],
                    title=item["title"],
                    url=item["url"],
                    validated=validated
                )
            else:
                print(f" -> (Telegram not configured, skipping push notification)")

    return new_alerts_count

def main() -> None:
    parser = argparse.ArgumentParser(description="Claude Promo & Trial Monitor")
    parser.add_argument("--once", action="store_true", help="Run once and exit (no loop)")
    args = parser.parse_args()

    print("========================================")
    print("   Claude Promo & Trial Monitor")
    print("========================================")
    init_db()
    print("SQLite database initialized.")

    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[WARN] Telegram bot credentials missing in .env.")
        print("[WARN] Running in DRY-RUN mode (console output only).")
    else:
        print("[OK] Telegram bot alerts configured.")

    if args.once:
        print("Running single check iteration...")
        count = run_pipeline()
        print(f"Done. Discovered {count} new alert(s).")
        return

    print(f"Starting polling loop (interval: {POLL_INTERVAL}s). Press Ctrl+C to stop.")
    try:
        while True:
            print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Checking sources...")
            count = run_pipeline()
            print(f"Check complete. {count} new alert(s) found.")
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        print("\nMonitor stopped by user.")
        sys.exit(0)

if __name__ == "__main__":
    main()
