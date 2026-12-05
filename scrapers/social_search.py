import hashlib
import time
from ddgs import DDGS
from filter_engine import validate_item

def fetch_social_referrals() -> list[dict]:
    queries = [
        '(site:x.com OR site:twitter.com) ("claude.ai/referral" OR "claude guest pass")',
        '(site:threads.net OR site:bsky.app) ("claude.ai/referral" OR "claude guest pass")'
    ]

    items = []

    for q in queries:
        try:
            ddgs = DDGS()
            results = list(ddgs.text(q, max_results=8))
            for r in results:
                title = r.get("title", "").strip()
                url = r.get("href", "").strip()
                body = r.get("body", "").strip()

                if not title or not url:
                    continue

                validated = validate_item(title, url, body)
                if not validated:
                    continue

                uid = hashlib.sha256(url.encode()).hexdigest()[:16]
                
                # Determine platform label
                source_label = "Social"
                if "x.com" in url or "twitter.com" in url:
                    source_label = "Twitter / X"
                elif "threads.net" in url:
                    source_label = "Threads"
                elif "bsky.app" in url:
                    source_label = "Bluesky"

                items.append({
                    "id": f"social_{uid}",
                    "source": source_label,
                    "title": title,
                    "url": url,
                    "snippet": body[:300],
                    "validated": validated
                })
            time.sleep(0.5)
        except Exception:
            continue

    return items
