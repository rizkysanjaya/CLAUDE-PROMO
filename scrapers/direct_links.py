import hashlib
from ddgs import DDGS
from filter_engine import validate_item, extract_referral_links

def fetch_direct_referral_links() -> list[dict]:
    queries = [
        '"claude.ai/referral/"',
        'site:github.com "claude.ai/referral"',
        'site:news.ycombinator.com "claude.ai/referral"'
    ]

    items = []
    ddgs = DDGS()

    for q in queries:
        try:
            results = list(ddgs.text(q, max_results=5))
            for r in results:
                title = r.get("title", "").strip()
                url = r.get("href", "").strip()
                body = r.get("body", "").strip()

                if not title or not url:
                    continue

                validated = validate_item(title, url, body)
                # Only keep items that actually contain direct referral links
                if not validated or validated["type"] != "direct_link":
                    continue

                uid = hashlib.sha256(url.encode()).hexdigest()[:16]
                items.append({
                    "id": f"direct_{uid}",
                    "source": "Web / Community Drop",
                    "title": title,
                    "url": url,
                    "snippet": body[:300],
                    "validated": validated
                })
        except Exception:
            continue

    return items
