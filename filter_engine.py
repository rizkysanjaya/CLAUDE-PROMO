import re
from typing import Optional
from datetime import datetime, timezone
import httpx

REFERRAL_URL_REGEX = re.compile(
    r"https?://(?:www\.)?claude\.ai/referral/[a-zA-Z0-9_\-]+",
    re.IGNORECASE
)

SHORTLINK_REGEX = re.compile(
    r"https?://(?:t\.co|bit\.ly|tinyurl\.com)/[a-zA-Z0-9_\-]+",
    re.IGNORECASE
)

# User giveaway / pass phrases
USER_OFFER_REGEX = re.compile(
    r"\b(guest\s*pass(?:es)?|referral\s*(?:code|link)|dm\s*me|giveaway|invitation\s*link|3/3\s*available|2/3\s*available|1/3\s*available|free\s*week\s*of\s*claude|\/passes)\b",
    re.IGNORECASE
)

# Blacklist of SEO junk, articles, news, guides
ARTICLE_BLACKLIST = re.compile(
    r"\b(how\s+to\s+get|ways\s+to\s+get|proven\s+ways|pricing|plans\s+&\s+pricing|what\s+is|overview|everything\s+you\s+need|comprehensive\s+guide|review|best\s+ways|tutorial|deals|coupon\s+code|discount\s+guide)\b",
    re.IGNORECASE
)

BLOG_DOMAINS = [
    "ghacks.net", "bleepingcomputer.com", "xda-developers.com", "gamsgo.com",
    "datastudios.org", "resourify.com", "costgoat.com", "opentherank.com",
    "techradar.com", "theverge.com", "zdnet.com", "venturebeat.com", "forbes.com"
]

MONTHS_MAP = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12
}

def get_tweet_age_hours(url: str) -> Optional[float]:
    m = re.search(r"/status/(\d+)", url)
    if not m:
        return None
    try:
        tweet_id = int(m.group(1))
        timestamp_ms = (tweet_id >> 22) + 1288834974657
        tweet_dt = datetime.fromtimestamp(timestamp_ms / 1000.0, tz=timezone.utc)
        now = datetime.now(timezone.utc)
        return (now - tweet_dt).total_seconds() / 3600.0
    except Exception:
        return None

def is_recent_post(title: str, url: str, snippet: str, max_age_hours: int = 24) -> bool:
    combined = f"{title}\n{snippet}"

    # 1. Exact Tweet age check (bulletproof timestamp extraction from Snowflake ID)
    tweet_age = get_tweet_age_hours(url)
    if tweet_age is not None:
        return tweet_age <= max_age_hours

    # 2. Hard reject old years
    now = datetime.now(timezone.utc)
    if re.search(r"\b(2023|2024|2025)\b", combined) and now.year >= 2026:
        return False

    # 3. Reject old relative times
    if re.search(r"\b\d+\s+(?:weeks?|months?|years?)\s+ago\b", combined, re.IGNORECASE):
        return False

    rel_days = re.search(r"\b(\d+)\s+days?\s+ago\b", combined, re.IGNORECASE)
    if rel_days:
        days = int(rel_days.group(1))
        return (days * 24) <= max_age_hours

    # Positive relative times: mins, hours, today, just now
    if re.search(r"\b\d+\s+(?:mins?|minutes?|hours?)\s+ago\b", combined, re.IGNORECASE):
        return True
    if re.search(r"\b(just now|today|yesterday)\b", combined, re.IGNORECASE):
        return True

    # 4. Check explicit dates like 'Mar 16', 'June 15'
    months_pattern = r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(\d{1,2})(?:,?\s*(\d{4}))?\b"
    date_match = re.search(months_pattern, combined, re.IGNORECASE)
    if date_match:
        try:
            m_str = date_match.group(1)[:3].title()
            d_num = int(date_match.group(2))
            y_num = int(date_match.group(3)) if date_match.group(3) else now.year
            post_dt = datetime(y_num, MONTHS_MAP[m_str], d_num, 12, 0, 0, tzinfo=timezone.utc)
            age_hours = (now - post_dt).total_seconds() / 3600.0
            return 0 <= age_hours <= max_age_hours
        except Exception:
            return False

    return False

def resolve_shortlinks(text: str) -> list[str]:
    resolved = []
    shortlinks = SHORTLINK_REGEX.findall(text)
    for link in shortlinks:
        try:
            resp = httpx.head(
                link,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                follow_redirects=True,
                timeout=4.0
            )
            final_url = str(resp.url)
            if "claude.ai/referral/" in final_url:
                resolved.append(final_url)
        except Exception:
            continue
    return resolved

def extract_referral_links(text: str) -> list[str]:
    direct_links = REFERRAL_URL_REGEX.findall(text)
    resolved_links = resolve_shortlinks(text)
    all_links = direct_links + resolved_links
    return list(dict.fromkeys(all_links))

def validate_item(title: str, url: str, snippet: str, max_age_hours: int = 24, force_recent: bool = True) -> Optional[dict]:
    # Check recency first!
    if force_recent and not is_recent_post(title, url, snippet, max_age_hours=max_age_hours):
        return None

    combined_text = f"{title}\n{snippet}"
    ref_links = extract_referral_links(combined_text)

    # If it contains a direct claude.ai/referral/... link on a RECENT post, accept!
    if ref_links:
        return {
            "type": "direct_link",
            "referral_urls": ref_links,
            "title": title,
            "url": url,
            "snippet": snippet
        }

    # If domain is a known news/blog aggregator, reject!
    for d in BLOG_DOMAINS:
        if d in url.lower():
            return None

    # If title looks like an SEO article, reject!
    if ARTICLE_BLACKLIST.search(title):
        return None

    # Check if it's a genuine user offer/giveaway on social media
    if USER_OFFER_REGEX.search(title) or USER_OFFER_REGEX.search(snippet):
        return {
            "type": "user_giveaway",
            "referral_urls": [],
            "title": title,
            "url": url,
            "snippet": snippet
        }

    return None
