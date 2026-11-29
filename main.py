
import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

WELCOME = (
    "Привет! 🤖 Я AI Creator.\n\n"
    "Я помогу создавать идеи для изображений, "
    "придумывать сцены и писать сценарии.\n\n"
    "Выбери режим ниже 👇"
)

def menu():
    keyboard = [
        [InlineKeyboardButton("🎨 Создать изображение", callback_data="image")],
        [InlineKeyboardButton("🖼 Редактировать фото", callback_data="edit")],
        [InlineKeyboardButton("🎬 Придумать сценарий", callback_data="story")],
        [InlineKeyboardButton("ℹ️ Помощь", callback_data="help")],
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(WELCOME, reply_markup=menu())

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    modes = {
        "image": (
            "🎨 Режим создания изображения.\n\n"
            "Опиши персонажа, одежду, позу и фон. "
            "Я помогу составить подробный запрос для генерации."
        ),
        "edit": (
            "🖼 Режим редактирования фото.\n\n"
            "Отправь фотографию и напиши, что хочешь изменить: "
            "фон, одежду, освещение или позу.\n"
            "Работаем с согласованными фотографиями и взрослыми персонажами."
        ),
        "story": (
            "🎬 Режим сценариев.\n\n"
            "Опиши идею, героев и место действия. "
            "Я помогу придумать сюжет и диалоги."
        ),
        "help": (
            "ℹ️ Как пользоваться:\n"
            "1. Выбери режим.\n"
            "2. Отправь описание или фото.\n"
            "3. Получи помощь с идеей и сценарием.\n\n"
            "Для возврата в меню напиши /start."
        ),
    }

    context.user_data["mode"] = query.data
    await query.message.reply_text(modes.get(query.data, "Выбери режим."))

async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("mode") != "edit":
        await update.message.reply_text(
            "Сначала выбери режим «Редактировать фото» через /start."
        )
        return

    await update.message.reply_text(
        "Фото получил! 📷 Теперь напиши, какие изменения хочешь.\n\n"
        "Пока я могу помочь составить запрос для редактора изображений."
    )

async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mode = context.user_data.get("mode")

    if not mode:
        await update.message.reply_text(
            "Сначала выбери режим командой /start."
        )
        return

    if mode == "story":
        answer = (
            "🎬 Твоя идея принята!\n\n"
            "Чтобы сделать сценарий точнее, добавь описание героев, "
            "места действия и желаемый финал."
        )
    elif mode == "image":
        answer = (
            "🎨 Описание принято!\n\n"
            "Для хорошего результата укажи внешность персонажа, "
            "позу, одежду, освещение и фон."
        )
    else:
        answer = (
            "🖼 Опиши изменения на фотографии. "
            "Я помогу подготовить запрос для редактора."
        )

    await update.message.reply_text(answer)

def main():
    if not TOKEN:
        raise RuntimeError("Не найден BOT_TOKEN в настройках GitHub.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.PHOTO, photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message))

    app.run_polling()

if __name__ == "__main__":
    main()
