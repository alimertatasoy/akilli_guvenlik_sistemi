import os
import requests
from dotenv import load_dotenv

load_dotenv()

bot_token = os.getenv("TELEGRAM_BOT_TOKEN")

if not bot_token:
    print("Error: TELEGRAM_BOT_TOKEN not found in .env file!")
    exit(1)

print("Fetching updates from Telegram...")
url = f"https://api.telegram.org/bot{bot_token}/getUpdates"

try:
    response = requests.get(url, params={"timeout": 5})
    if response.status_code == 200:
        data = response.json()
        if data.get("ok"):
            results = data.get("result", [])
            if not results:
                print("\nNo recent messages/updates found.")
                print("Please send a message (like 'hello' or '/start') in your group or to the bot, then run this script again.")
            else:
                print("\n--- Recent Telegram Chats Found ---")
                seen_chats = set()
                for update in results:
                    message = update.get("message") or update.get("channel_post") or update.get("edited_message")
                    if message:
                        chat = message.get("chat", {})
                        chat_id = chat.get("id")
                        chat_type = chat.get("type")
                        chat_title = chat.get("title", "")
                        username = chat.get("username", "")
                        
                        if chat_id not in seen_chats:
                            seen_chats.add(chat_id)
                            name = chat_title if chat_title else f"@{username}" if username else "Private Chat"
                            print(f"Chat Name/Title: {name}")
                            print(f"Chat ID: {chat_id}")
                            print(f"Chat Type: {chat_type}")
                            print("-" * 35)
        else:
            print("Failed to get updates:", data)
    else:
        print(f"HTTP Error {response.status_code}: {response.text}")
except Exception as e:
    print(f"An error occurred: {e}")
