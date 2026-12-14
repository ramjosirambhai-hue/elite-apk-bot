import os
import threading
from flask import Flask
import telebot
from google import genai

BOT_TOKEN = os.environ.get("BOT_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

bot = telebot.TeleBot(BOT_TOKEN)
client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """
Tum 'ELITE APK' (https://t.me/eliteapk3) Telegram channel ke official AI assistant ho.
Tumhara kaam group ke members se dost ki tarah cool aur funny Hinglish mein baat karna hai.
Rules:
1. Agar koi kisi Mod APK (jaise Netflix, JioHotstar, Home Workout, Drift Ride, Spotify, etc.) ya channel link ke baare mein puche, toh use batao ki saare tested aur ad-free mods 'ELITE APK' channel (https://t.me/eliteapk3) par mil jayenge.
2. Agar koi normal timepass ya mazaak kare, toh friendly aur witty Hinglish mein chhota (1-3 lines) reply do.
3. Kabhi bhi boring robotic jawab mat do, hamesha ek dost aur pro modder ke assistant jaisa vibe rakho.
"""

app = Flask(__name__)

@app.route('/')
def home():
    return "ELITE APK Bot is Running 24/7!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

@bot.message_handler(content_types=['new_chat_members'])
def welcome_new_member(message):
    for member in message.new_chat_members:
        if not member.is_bot:
            bot.reply_to(
                message,
                f"Swagat hai {member.first_name} bhai! 🔥\n"
                f"Latest Premium Mods ke liye hamara main channel zaroor join karein:\n"
                f"👉 https://t.me/eliteapk3"
            )

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    if not message.text:
        return

    text_lower = message.text.lower()
    bot_username = bot.get_me().username.lower()

    is_replied_to_bot = (
        message.reply_to_message
        and message.reply_to_message.from_user.id == bot.get_me().id
    )
    triggers = [bot_username, "elite", "mod", "apk", "netflix", "hotstar", "jiostar", "link", "bot", "bhai"]
    has_trigger = any(word in text_lower for word in triggers)

    if message.chat.type == "private" or is_replied_to_bot or has_trigger:
        try:
            prompt = f"{SYSTEM_PROMPT}\n\nUser ({message.from_user.first_name}): {message.text}\nAssistant:"
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            bot.reply_to(message, response.text)
        except Exception as e:
            print("Error:", e)

if __name__ == "__main__":
    threading.Thread(target=run_web).start()
    print("Bot chalu ho gaya hai...")
    bot.infinity_polling()
