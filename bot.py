import os
import sqlite3
from datetime import datetime
from dotenv import load_dotenv

from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)

load_dotenv()
TOKEN = os.getenv("8698722876:AAFO2tF_6KQ4_NlA7bLMCuyTJyHKFAJVkMo")

conn = sqlite3.connect("bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    phone TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    date TEXT
)
""")

conn.commit()

def phone_keyboard():
    return ReplyKeyboardMarkup(
        [[KeyboardButton("📱 Надіслати номер", request_contact=True)]],
        resize_keyboard=True
    )

def main_menu():
    return ReplyKeyboardMarkup(
        [
            ["📅 Забронювати"],
            ["📂 Мої бронювання"],
            ["💰 Тарифи"],
            ["📜 Правила"]
        ],
        resize_keyboard=True
    )

def is_auth(user_id):
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    return cursor.fetchone()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not is_auth(user_id):
        await update.message.reply_text("Привіт! Авторизуйся 👇", reply_markup=phone_keyboard())
    else:
        await update.message.reply_text("Головне меню 👇", reply_markup=main_menu())

async def contact_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.contact
    user_id = update.effective_user.id

    cursor.execute("INSERT OR REPLACE INTO users (user_id, phone) VALUES (?, ?)", (user_id, user.phone_number))
    conn.commit()

    await update.message.reply_text("✅ Успішна авторизація", reply_markup=main_menu())

async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id

    if not is_auth(user_id):
        await update.message.reply_text("Авторизуйся 👇", reply_markup=phone_keyboard())
        return

    if text == "📅 Забронювати":
        await update.message.reply_text("Введи дату (YYYY-MM-DD)")
        context.user_data["booking"] = True

    elif text == "📂 Мої бронювання":
        cursor.execute("SELECT date FROM bookings WHERE user_id=?", (user_id,))
        rows = cursor.fetchall()

        if not rows:
            await update.message.reply_text("Немає бронювань")
        else:
            msg = "📂 Твої бронювання:\n\n"
            for r in rows:
                msg += f"📅 {r[0]}\n"
            await update.message.reply_text(msg)

    elif text == "💰 Тарифи":
        await update.message.reply_text("💰 1 день — 100 грн\n7 днів — 600 грн")

    elif text == "📜 Правила":
        await update.message.reply_text("📜 1. Не псувати майно\n2. Оплата наперед")

async def booking_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("booking"):
        return

    user_id = update.effective_user.id
    text = update.message.text

    try:
        datetime.strptime(text, "%Y-%m-%d")

        cursor.execute("INSERT INTO bookings (user_id, date) VALUES (?, ?)", (user_id, text))
        conn.commit()

        context.user_data["booking"] = False

        await update.message.reply_text(f"✅ Заброньовано на {text}", reply_markup=main_menu())

    except:
        await update.message.reply_text("❌ Формат YYYY-MM-DD")

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.CONTACT, contact_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, booking_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_handler))

app.run_polling()
