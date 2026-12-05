import sys
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from notifier import send_telegram_message

def main():
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[ERROR] TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not configured in .env.")
        sys.exit(1)

    print(f"Testing Telegram connection with Chat ID: {TELEGRAM_CHAT_ID}...")
    success = send_telegram_message("🔔 <b>Claude Promo Monitor Test</b>\nTelegram notifier is working properly!")
    if success:
        print("[SUCCESS] Test message delivered to Telegram!")
    else:
        print("[FAILED] Could not send message. Check bot token and ensure you have pressed /start on the bot.")

if __name__ == "__main__":
    main()
