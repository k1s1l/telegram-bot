import logging
from datetime import datetime

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ==========================
# НАСТРОЙКИ
# ==========================

BOT_TOKEN = "8475116560:AAG4DYef0CEbAjfZEyTpb4tSmnns7sMkhyw"

# Сюда вставь свой Telegram ID
ADMIN_ID = 1089178805

# ==========================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# ==========================
# /start
# ==========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привіт!\n\n"
        "📸 Надішли одну фотографію для участі у фотобатлі."
    )

# ==========================
# Фото
# ==========================

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.effective_user

    username = (
        f"@{user.username}"
        if user.username
        else "Немає username"
    )

    user_id = user.id

    time = datetime.now().strftime("%d.%m.%Y %H:%M")

    photo = update.message.photo[-1].file_id

    caption = (
        "📤 МЕДІА НА КОНКУРС\n\n"
        f"👤 Учасник: {username}\n"
        f"🆔 ID: {user_id}\n"
        f"⏰ {time}"
    )

    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=photo,
        caption=caption
    )

    await update.message.reply_text(
        "✅ Ваша фотографія успішно відправлена!"
    )

# ==========================
# Если отправили не фото
# ==========================

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📸 Будь ласка, надішли фотографію."
    )

# ==========================
# Запуск
# ==========================

app = ApplicationBuilder().token(BOT_TOKEN).build()

app.add_handler(CommandHandler("start", start))

app.add_handler(
    MessageHandler(
        filters.PHOTO,
        photo_handler
    )
)

app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        text_handler
    )
)

print("Бот запущений!")

app.run_polling()
