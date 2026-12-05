import hashlib
import time
from typing import Optional
import httpx
from ddgs import DDGS

from filter_engine import validate_item
from config import BASE_DIR
import os

REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID", "").strip()
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "").strip()

_oauth_token: Optional[str] = None
_token_expiry: float = 0.0

def get_reddit_token() -> Optional[str]:
    global _oauth_token, _token_expiry
    if not REDDIT_CLIENT_ID or not REDDIT_CLIENT_SECRET:
        return None

    now = time.time()
    if _oauth_token and now < _token_expiry:
        return _oauth_token

    try:
        auth = httpx.BasicAuth(REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET)
        resp = httpx.post(
            "https://www.reddit.com/api/v1/access_token",
            auth=auth,
            data={"grant_type": "client_credentials"},
            headers={"User-Agent": "ClaudeReferralMonitor/1.0"},
            timeout=10.0
        )
        resp.raise_for_status()
        data = resp.json()
        _oauth_token = data.get("access_token")
        _token_expiry = now + data.get("expires_in", 3600) - 60
        return _oauth_token
    except Exception as err:
        print(f"[Reddit API Auth Error] {err}")
        return None

def fetch_reddit_api() -> list[dict]:
    token = get_reddit_token()
    if not token:
        return []

    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "ClaudeReferralMonitor/1.0"
    }
    endpoints = [
        "https://oauth.reddit.com/r/ClaudeCode/new?limit=25",
        "https://oauth.reddit.com/r/ClaudeAI/new?limit=25",
        "https://oauth.reddit.com/r/ClaudeCode/comments?limit=50",
        "https://oauth.reddit.com/r/ClaudeAI/comments?limit=50",
        'https://oauth.reddit.com/search?q="claude.ai/referral"&sort=new&limit=25'
    ]

    items = []
    for ep in endpoints:
        try:
            resp = httpx.get(ep, headers=headers, timeout=10.0)
            if resp.status_code != 200:
                continue
            data = resp.json()
            children = data.get("data", {}).get("children", [])
            for child in children:
                c_data = child.get("data", {})
                kind = child.get("kind", "") # t3=post, t1=comment
                
                if kind == "t1": # Comment
                    title = f"Comment by u/{c_data.get('author')} in r/{c_data.get('subreddit')}"
                    body = c_data.get("body", "")
                    permalink = c_data.get("permalink", "")
                    post_url = f"https://reddit.com{permalink}"
                    post_id = c_data.get("name")
                else: # Submission
                    title = c_data.get("title", "")
                    body = c_data.get("selftext", "")
                    permalink = c_data.get("permalink", "")
                    post_url = f"https://reddit.com{permalink}"
                    post_id = c_data.get("name")

                c_created = c_data.get("created_utc", 0)
                age_hours = (time.time() - c_created) / 3600.0
                if age_hours > 24.0: # Skip any comment/post older than 24 hours
                    continue

                validated = validate_item(title, post_url, body, force_recent=False)
                if not validated:
                    continue

                items.append({
                    "id": f"reddit_api_{post_id}",
                    "source": f"Reddit r/{c_data.get('subreddit', 'all')}",
                    "title": title,
                    "url": post_url,
                    "snippet": body[:300],
                    "validated": validated
                })
        except Exception as err:
            print(f"[Reddit API Fetch Error] {ep}: {err}")
            continue

    return items

def fetch_reddit_search() -> list[dict]:
    queries = [
        'site:reddit.com/r/ClaudeCode "claude.ai/referral"',
        'site:reddit.com/r/ClaudeAI "claude.ai/referral"',
        'site:reddit.com/r/ClaudeCode "guest pass"',
        'site:reddit.com/r/ClaudeAI "guest pass"',
        'site:reddit.com "claude.ai/referral"'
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

                if not title or not url or "reddit.com" not in url:
                    continue

                validated = validate_item(title, url, body)
                if not validated:
                    continue

                uid = hashlib.sha256(url.encode()).hexdigest()[:16]
                items.append({
                    "id": f"reddit_web_{uid}",
                    "source": "Reddit",
                    "title": title,
                    "url": url,
                    "snippet": body[:300],
                    "validated": validated
                })
        except Exception as err:
            continue

    return items

def fetch_reddit_referrals() -> list[dict]:
    api_items = fetch_reddit_api()
    if api_items:
        return api_items
    return fetch_reddit_search()
