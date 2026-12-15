import os
import re
import time
import threading
import traceback
from flask import Flask
import telebot
from telebot import types as tg_types
from google import genai
from google.genai import types

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)
client = genai.Client(api_key=GEMINI_API_KEY)

CHANNEL_LINK = "https://t.me/+oFUcyqwt5LJmZjQ9"

SYSTEM_PROMPT = f"""Tu ELITE APK ({CHANNEL_LINK}) ka official AI assistant hai. 
Tera kaam Telegram group aur personal chat mein users se friendly, witty aur helpful Hinglish mein baat karna hai.
- Agar koi mod APK, premium app, game ya channel link maange, toh use bata ki hamare official channel par jaakar search kare aur neeche diye button se join kare.
- Purana username @eliteapk3 kabhi mat likhna.
- Kabhi bhi text mein ** (double stars) ka use mat karna, normal clean text mein reply dena.
- Hamesha short, natural aur bhai-jaisi tone mein reply de (2-3 lines max)."""

app = Flask(__name__)

def get_channel_markup():
    markup = tg_types.InlineKeyboardMarkup()
    btn = tg_types.InlineKeyboardButton("🔥 Join ELITE APK Channel 🔥", url=CHANNEL_LINK)
    markup.add(btn)
    return markup

def is_user_admin(chat_id, user_id):
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ["creator", "administrator"]
    except Exception:
        return False

def contains_spam_link(text):
    pattern = r"(https?://|t\.me/|telegram\.me/|www\.|@[a-zA-Z0-9_]{4,}|\b[a-zA-Z0-9-]+\.(com|in|net|org|xyz|apk)\b)"
    return bool(re.search(pattern, text, re.IGNORECASE))

def should_reply_in_group(message, bot_id):
    text = (message.text or "").lower()
    if message.reply_to_message and message.reply_to_message.from_user and message.reply_to_message.from_user.id == bot_id:
        return True
    triggers = ["mod", "apk", "app", "game", "link", "download", "premium", "chahiye", "elite", "bot", "assistant", "?"]
    return any(word in text for word in triggers)

def delete_later(chat_id, message_id, delay=10):
    def _del():
        time.sleep(delay)
        try:
            bot.delete_message(chat_id, message_id)
        except Exception:
            pass
    threading.Thread(target=_del, daemon=True).start()

@app.route("/", methods=["GET", "HEAD"])
def home():
    return "ELITE APK Bot is Running 24/7!", 200

@bot.message_handler(commands=["start", "help"])
def send_welcome(message):
    bot.reply_to(
        message,
        "Swagat hai bhai ELITE APK Assistant mein! 🔥\nKaunsa mod APK ya app chahiye? Bas naam likh ke bhej de!\n\nCommands:\n/channel - Official Channel Link\n/rules - Group Rules\n/request <app name> - Naye Mod ki request",
        reply_markup=get_channel_markup()
    )

@bot.message_handler(commands=["channel"])
def send_channel(message):
    bot.reply_to(
        message,
        f"Sabhi latest Mod APKs aur premium apps ke liye neeche button par click karke hamare official channel se jud jao! 👇\n\nLink: {CHANNEL_LINK}",
        reply_markup=get_channel_markup()
    )

@bot.message_handler(commands=["rules"])
def send_rules(message):
    rules_text = (
        "📜 ELITE APK Group Rules:\n\n"
        "1. Kisi bhi doosre channel, group ya website ka link share karna mana hai (Auto-Delete + Ban).\n"
        "2. Group mein gaali-galoch ya spam bilkul na karein.\n"
        "3. Koi bhi Mod APK chahiye ho toh /request likh kar app ka naam bhejein.\n"
        "4. Admins ki respect karein."
    )
    bot.reply_to(message, rules_text, reply_markup=get_channel_markup())

@bot.message_handler(commands=["request"])
def handle_request(message):
    app_name = message.text.replace("/request", "", 1).strip()
    if not app_name:
        bot.reply_to(message, "Bhai app ka naam bhi likh! Jaise: /request Spotify Mod")
        return
    user_name = message.from_user.first_name or "Bhai"
    bot.reply_to(
        message,
        f"✅ Request Note Ho Gayi!\n\n👤 User: {user_name}\n📱 App: {app_name}\n\nAdmin jald hi isko check karke channel par upload karenge. Tab tak channel join karke rakho! 👇",
        reply_markup=get_channel_markup()
    )

@bot.message_handler(content_types=["new_chat_members"])
def welcome_new_member(message):
    for member in message.new_chat_members:
        if not member.is_bot:
            bot.reply_to(
                message,
                f"Swagat hai bhai {member.first_name} ELITE APK family mein! 🔥 Koi bhi Mod APK chahiye ho toh bas naam likh de!",
                reply_markup=get_channel_markup()
            )

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    text = message.text or message.caption
    if not text:
        return

    is_group = message.chat.type in ["group", "supergroup"]

    # 1. Anti-Spam Link Blocker (Sirf Group mein non-admins ke liye)
    if is_group and contains_spam_link(text):
        # Anonymous admin ya real admin ko chhodkar baaki sabka link delete karega
        is_anon_admin = message.sender_chat and message.sender_chat.id == message.chat.id
        if not is_anon_admin and not is_user_admin(message.chat.id, message.from_user.id):
            try:
                bot.delete_message(message.chat.id, message.message_id)
                warn = bot.send_message(
                    message.chat.id,
                    f"⚠️ {message.from_user.first_name}, group mein kisi bhi tarah ka link ya promotion share karna mana hai!"
                )
                delete_later(message.chat.id, warn.message_id, delay=10)
            except Exception as e:
                print(f"Delete link error: {e}", flush=True)
            return

    # 2. Smart Reply Filter (Group mein har faltu message par nahi bolega)
    if is_group:
        bot_id = bot.get_me().id
        if not should_reply_in_group(message, bot_id):
            return

    # 3. Gemini AI Reply + Join Button
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=text,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.7,
                ),
            )
            reply_text = response.text or "Bhai sabhi Mod APKs aur apps ke liye neeche button se hamara official channel join kar le! 👇"
            bot.reply_to(message, reply_text, reply_markup=get_channel_markup())
            return
        except Exception as e:
            print(f"GEMINI ERROR (attempt {attempt + 1}): {e}", flush=True)
            if "503" in str(e) and attempt == 0:
                time.sleep(2)
                continue
            bot.reply_to(
                message,
                "Bhai koi bhi Mod APK ya premium app download karne ke liye neeche button par click karke official channel join kar le! 👇",
                reply_markup=get_channel_markup()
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
