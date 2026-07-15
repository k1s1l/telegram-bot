import os
import sqlite3
from datetime import datetime

from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ===========================
# Загрузка .env
# ===========================
load_dotenv()

TOKEN = os.getenv("8475116560:AAG4DYef0CEbAjfZEyTpb4tSmnns7sMkhyw")

if not TOKEN:
    raise ValueError(
        "BOT_TOKEN не найден! Добавь его в Railway Variables или .env"
    )

# ===========================
# База данных
# ===========================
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

# ===========================
# Клавиатуры
# ===========================
def phone_keyboard():
    return ReplyKeyboardMarkup(
        [
            [
                KeyboardButton(
                    "📱 Надіслати номер",
                    request_contact=True
                )
            ]
        ],
        resize_keyboard=True
    )


def main_menu():
    return ReplyKeyboardMarkup(
        [
            ["📅 Забронювати"],
            ["📂 Мої бронювання"],
            ["💰 Тарифи"],
            ["📜 Правила"],
        ],
        resize_keyboard=True,
    )

# ===========================
# Проверка авторизации
# ===========================
def is_auth(user_id):
    cursor.execute(
        "SELECT user_id FROM users WHERE user_id=?",
        (user_id,),
    )
    return cursor.fetchone() is not None

# ===========================
# /start
# ===========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if is_auth(user_id):
        await update.message.reply_text(
            "Головне меню 👇",
            reply_markup=main_menu()
        )
    else:
        await update.message.reply_text(
            "Привіт! Авторизуйся 👇",
            reply_markup=phone_keyboard()
        )

# ===========================
# Контакт
# ===========================
async def contact_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    contact = update.message.contact
    user_id = update.effective_user.id

    cursor.execute(
        """
        INSERT OR REPLACE INTO users(user_id, phone)
        VALUES(?, ?)
        """,
        (
            user_id,
            contact.phone_number,
        ),
    )

    conn.commit()

    await update.message.reply_text(
        "✅ Авторизація успішна!",
        reply_markup=main_menu(),
    )

# ===========================
# Бронирование
# ===========================
async def booking_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("booking"):
        return

    text = update.message.text
    user_id = update.effective_user.id

    try:
        datetime.strptime(text, "%Y-%m-%d")

        cursor.execute(
            """
            INSERT INTO bookings(user_id, date)
            VALUES(?, ?)
            """,
            (
                user_id,
                text,
            ),
        )

        conn.commit()

        context.user_data["booking"] = False

        await update.message.reply_text(
            f"✅ Заброньовано на {text}",
            reply_markup=main_menu(),
        )

    except ValueError:
        await update.message.reply_text(
            "❌ Неправильний формат.\nПриклад:\n2026-07-15"
        )

# ===========================
# Меню
# ===========================
async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id

    if not is_auth(user_id):
        await update.message.reply_text(
            "Спочатку авторизуйся 👇",
            reply_markup=phone_keyboard(),
        )
        return

    if text == "📅 Забронювати":
        context.user_data["booking"] = True

        await update.message.reply_text(
            "Введи дату у форматі:\n2026-07-15"
        )

    elif text == "📂 Мої бронювання":

        cursor.execute(
            "SELECT date FROM bookings WHERE user_id=?",
            (user_id,),
        )

        rows = cursor.fetchall()

        if not rows:
            await update.message.reply_text(
                "У тебе поки немає бронювань."
            )
        else:
            msg = "📂 Твої бронювання:\n\n"

            for row in rows:
                msg += f"📅 {row[0]}\n"

            await update.message.reply_text(msg)

    elif text == "💰 Тарифи":
        await update.message.reply_text(
            "💰 Тарифи:\n\n"
            "1 день — 100 грн\n"
            "7 днів — 600 грн"
        )

    elif text == "📜 Правила":
        await update.message.reply_text(
            "📜 Правила:\n\n"
            "1. Не псувати майно.\n"
            "2. Оплата наперед."
        )

# ===========================
# Запуск
# ===========================
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.CONTACT, contact_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, booking_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_handler))

print("Бот запущений...")

app.run_polling()
