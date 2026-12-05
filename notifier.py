import html
import httpx
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

def send_telegram_message(text: str) -> bool:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[Notifier] Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID.")
        return False

    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": False
    }

    try:
        response = httpx.post(TELEGRAM_API_URL, json=payload, timeout=10.0)
        response.raise_for_status()
        data = response.json()
        return data.get("ok", False)
    except httpx.HTTPError as err:
        print(f"[Notifier Error] HTTP error while sending Telegram message: {err}")
        return False

def send_referral_alert(source: str, title: str, url: str, validated: dict) -> bool:
    safe_title = html.escape(title)
    safe_source = html.escape(source)
    snippet = validated.get("snippet", "")
    safe_snippet = html.escape(snippet[:300]) if snippet else ""
    alert_type = validated.get("type", "user_giveaway")
    direct_links = validated.get("referral_urls", [])

    message_lines = []

    if alert_type == "direct_link" and direct_links:
        message_lines.append("🎫 <b>CLAUDE GUEST PASS / REFERRAL LINK DETECTED!</b>")
        message_lines.append("")
        for dlink in direct_links:
            message_lines.append(f"⚡ <b>DIRECT CLAIM LINK:</b>")
            message_lines.append(f"👉 <a href=\"{dlink}\"><b>CLAIM 7-DAY CLAUDE PRO NOW</b></a>")
        message_lines.append("")
        message_lines.append(f"📍 <b>Platform:</b> {safe_source}")
        if safe_snippet:
            message_lines.append(f"💬 <b>Post:</b> <i>\"{safe_snippet}\"</i>")
        message_lines.append(f"🔗 <a href=\"{url}\">View Source Post</a>")
    else:
        message_lines.append("🎁 <b>CLAUDE GUEST PASS GIVEAWAY POST</b>")
        message_lines.append(f"📍 <b>Platform:</b> {safe_source}")
        message_lines.append(f"📌 <b>Title:</b> {safe_title}")
        if safe_snippet:
            message_lines.append(f"💬 <b>Content:</b> <i>\"{safe_snippet}\"</i>")
        message_lines.append("")
        message_lines.append("⚡ <b>Action:</b> DM the poster or reply to claim before passes run out!")
        message_lines.append(f"🔗 <a href=\"{url}\">Open Thread & Contact User</a>")

    message = "\n".join(message_lines)
    return send_telegram_message(message)
