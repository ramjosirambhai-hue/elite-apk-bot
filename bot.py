import os
import time
import threading
import traceback
from flask import Flask
import telebot
from google import genai
from google.genai import types

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)
client = genai.Client(api_key=GEMINI_API_KEY)

CHANNEL_LINK = "https://t.me/+oFUcyqwt5LJmZjQ9"

SYSTEM_PROMPT = f"""Tu ELITE APK ({CHANNEL_LINK}) ka official AI assistant hai. 
Tera kaam Telegram group aur personal chat mein users se friendly, witty aur helpful Hinglish mein baat karna hai.
- Agar koi mod APK, premium app, game ya channel link maange, toh use bata ki hamare official channel par jaakar search kare aur yeh link de: {CHANNEL_LINK}
- Purana username @eliteapk3 kabhi mat likhna, hamesha sirf {CHANNEL_LINK} link hi dena.
- Kabhi bhi text mein ** (double stars) ka use mat karna, normal clean text mein reply dena.
- Hamesha short, natural aur bhai-jaisi tone mein reply de (2-4 lines max)."""

app = Flask(__name__)

@app.route("/", methods=["GET", "HEAD"])
def home():
    return "ELITE APK Bot is Running 24/7!", 200

@bot.message_handler(commands=["start", "help"])
def send_welcome(message):
    bot.reply_to(
        message,
        f"Swagat hai bhai ELITE APK Assistant mein! 🔥\nKaunsa mod APK ya app chahiye? Bas naam likh ke bhej de!\n\nOfficial Channel: {CHANNEL_LINK}"
    )

@bot.message_handler(content_types=["new_chat_members"])
def welcome_new_member(message):
    for member in message.new_chat_members:
        if not member.is_bot:
            bot.reply_to(
                message,
                f"Swagat hai bhai {member.first_name} ELITE APK family mein! 🔥 Koi bhi Mod APK chahiye ho toh bas naam likh de!\n\nChannel Link: {CHANNEL_LINK}"
            )

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    if not message.text:
        return
    print(f"Message received: {message.text}", flush=True)
    
    # Agar server busy (503) ho toh 2 baar try karega
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=message.text,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.7,
                ),
            )
            reply_text = response.text or f"Bhai sabhi Mod APKs aur apps ke liye hamara official channel join kar le:\n{CHANNEL_LINK}"
            bot.reply_to(message, reply_text)
            return
        except Exception as e:
            print(f"GEMINI ERROR (attempt {attempt + 1}): {e}", flush=True)
            if "503" in str(e) and attempt == 0:
                time.sleep(2)
                continue
            # Agar fir bhi server busy ho toh technical error ki jagah seedha link bhej de
            bot.reply_to(
                message,
                f"Bhai koi bhi Mod APK ya premium app download karne ke liye hamara official channel join kar le aur wahan search kar:\n{CHANNEL_LINK}"
            )
            return

def run_bot():
    time.sleep(5)
    while True:
        try:
            print("Starting bot polling...", flush=True)
            bot.remove_webhook()
            bot.infinity_polling(timeout=30, long_polling_timeout=20, skip_pending=True)
        except Exception as e:
            print(f"BOT POLLING ERROR (retrying in 5s): {e}", flush=True)
            time.sleep(5)

if __name__ == "__main__":
    t = threading.Thread(target=run_bot, daemon=True)
    t.start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
