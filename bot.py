import logging
from datetime import datetime

from telegram import (
    Update,
    KeyboardButton,
    ReplyKeyboardMarkup,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)

# ───────── CONFIG ─────────
BOT_TOKEN = "8698722876:AAEQa-79r2Ue55xxXLJ8tJlOK9q2JMnA62o"
PRICE_PER_HOUR = 100

logging.basicConfig(level=logging.INFO)

# ───────── STATES ─────────
(
    AUTH,
    MAIN_MENU,
    CHOOSE_LOCATION,
    BROWSE_DEPOTS,
    CHOOSE_TIME,
    WAIT_PAYMENT,
) = range(6)

# ───────── DATA ─────────
DEPOT_DB = {
    "Локація 1": {f"Депо A-{i}": True for i in range(1, 25)},
    "Локація 2": {f"Депо B-{i}": True for i in range(1, 25)},
}

TERMS_TEXT = (
    "📋 *Умови використання*\n\n"
    "1. Бронювання тільки після оплати\n"
    "2. Мінімум 1 година\n"
    "3. Повернення немає\n"
    "4. Авто-звільнення після завершення часу"
)

# ───────── KEYBOARDS ─────────
def main_menu_keyboard():
    return ReplyKeyboardMarkup(
        [
            ["🏠 Забронювати депо"],
            ["📦 Мої депо"],
            ["📋 Умови використання"],
            ["💰 Тарифи"],
        ],
        resize_keyboard=True,
    )


def location_keyboard():
    return ReplyKeyboardMarkup(
        [[loc] for loc in DEPOT_DB.keys()] + [["🔙 Головне меню"]],
        resize_keyboard=True,
    )

# ───────── GLOBAL MENU ─────────
async def global_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return MAIN_MENU

    text = update.message.text.strip()

    if text == "🔙 Головне меню":
        await update.message.reply_text("📋 Меню", reply_markup=main_menu_keyboard())
        return MAIN_MENU

    if text == "🏠 Забронювати депо":
        await update.message.reply_text("Оберіть локацію:", reply_markup=location_keyboard())
        return CHOOSE_LOCATION

    if text == "📦 Мої депо":
        bookings = context.user_data.get("bookings", [])
        if bookings:
            msg = "\n".join(
                [f"{b['depot']} | {b['hours']}h | {b['price']} грн" for b in bookings]
            )
        else:
            msg = "Немає бронювань"

        await update.message.reply_text(msg, reply_markup=main_menu_keyboard())
        return MAIN_MENU

    if text == "📋 Умови використання":
        await update.message.reply_text(TERMS_TEXT, parse_mode="Markdown")
        return MAIN_MENU

    if text == "💰 Тарифи":
        await update.message.reply_text("100 грн / година")
        return MAIN_MENU

    return MAIN_MENU

# ───────── START ─────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = ReplyKeyboardMarkup(
        [[KeyboardButton("📱 Поділитися номером", request_contact=True)]],
        resize_keyboard=True,
    )
    await update.message.reply_text("Надішліть номер", reply_markup=keyboard)
    return AUTH

# ───────── AUTH ─────────
async def handle_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["bookings"] = []

    await update.message.reply_text(
        "✅ Дякуємо. Авторизацію пройдено!",
        reply_markup=main_menu_keyboard()
    )
    return MAIN_MENU

# ───────── LOCATION ─────────
async def choose_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    check = await global_menu(update, context)
    if check != MAIN_MENU:
        return check

    text = update.message.text.strip()

    if text not in DEPOT_DB:
        await update.message.reply_text("❌ Обери кнопку з меню")
        return CHOOSE_LOCATION

    context.user_data["location"] = text

    buttons = [
        [InlineKeyboardButton(d, callback_data=f"depot|{d}")]
        for d in DEPOT_DB[text].keys()
    ]

    await update.message.reply_text(
        "Оберіть депо:",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

    return BROWSE_DEPOTS

# ───────── DEPOT ─────────
async def browse(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    depot = q.data.split("|")[1]
    context.user_data["depot"] = depot

    buttons = []
    for i in range(1, 25, 6):
        row = []
        for j in range(i, min(i + 6, 25)):
            row.append(InlineKeyboardButton(f"{j}h", callback_data=f"time|{j}"))
        buttons.append(row)

    await q.edit_message_text(
        f"{depot}\n⏳ Виберіть час:",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

    return CHOOSE_TIME

# ───────── TIME ─────────
async def choose_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    hours = int(q.data.split("|")[1])
    context.user_data["hours"] = hours

    price = hours * PRICE_PER_HOUR
    depot = context.user_data["depot"]

    await q.edit_message_text(
        f"{depot}\n{hours}h | {price} грн\n\n💳 4444 3333 2222 1111",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Я оплатив", callback_data="paid")]
        ])
    )

    return WAIT_PAYMENT

# ───────── PAYMENT ─────────
async def wait_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    depot = context.user_data["depot"]
    hours = context.user_data["hours"]
    price = hours * PRICE_PER_HOUR

    context.user_data.setdefault("bookings", []).append({
        "depot": depot,
        "hours": hours,
        "price": price
    })

    route_url = f"https://www.google.com/maps/search/?api=1&query={depot}"

    await q.edit_message_text(
        f"✅ Заброньовано\n{depot}\n{hours}h | {price} грн",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🗺 Проложити маршрут", url=route_url)]
        ])
    )

    return MAIN_MENU

# ───────── RUN ─────────
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            AUTH: [MessageHandler(filters.CONTACT, handle_contact)],
            MAIN_MENU: [MessageHandler(filters.TEXT, global_menu)],
            CHOOSE_LOCATION: [MessageHandler(filters.TEXT, choose_location)],
            BROWSE_DEPOTS: [CallbackQueryHandler(browse)],
            CHOOSE_TIME: [CallbackQueryHandler(choose_time)],
            WAIT_PAYMENT: [CallbackQueryHandler(wait_payment)],
        },
        fallbacks=[CommandHandler("start", start)],
    )

    app.add_handler(conv)
    app.run_polling()

if __name__ == "__main__":
    main()