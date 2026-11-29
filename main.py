
import os
import logging
from io import BytesIO

from PIL import Image
from google import genai
from google.genai import types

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
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-2.5-flash-image"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def menu():
    keyboard = [
        [InlineKeyboardButton("🖼 Редактировать фото", callback_data="edit")],
        [InlineKeyboardButton("🎨 Идея изображения", callback_data="image")],
        [InlineKeyboardButton("🎬 Сценарий", callback_data="story")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "Привет! Я AI Creator 🤖\n\n"
        "Выбери режим работы:",
        reply_markup=menu()
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    context.user_data["mode"] = query.data
    context.user_data.pop("photo", None)

    messages = {
        "edit": "🖼 Отправь фотографию, а затем напиши, что изменить.",
        "image": "🎨 Опиши изображение, которое хочешь создать.",
        "story": "🎬 Опиши идею сценария.",
    }

    await query.message.reply_text(messages.get(query.data, "Выбери режим."))


async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("mode") != "edit":
        await update.message.reply_text(
            "Сначала выбери «Редактировать фото» через /start."
        )
        return

    try:
        file = await update.message.photo[-1].get_file()
        data = await file.download_as_bytearray()
        context.user_data["photo"] = bytes(data)

        await update.message.reply_text(
            "Фото получил! 📷\n"
            "Теперь напиши, что именно нужно изменить."
        )
    except Exception:
        logger.exception("Photo download failed")
        await update.message.reply_text("Не удалось загрузить фото. Попробуй ещё раз.")


async def edit_photo(update: Update, context: ContextTypes.DEFAULT_TYPE, prompt: str):
    if not API_KEY:
        await update.message.reply_text("Не найден GEMINI_API_KEY в GitHub Secrets.")
        return

    data = context.user_data.get("photo")
    if not data:
        await update.message.reply_text("Сначала отправь фотографию.")
        return

    status = await update.message.reply_text("⏳ ИИ редактирует фотографию...")

    try:
        img = Image.open(BytesIO(data)).convert("RGB")
        client = genai.Client(api_key=API_KEY)

        response = client.models.generate_content(
            model=MODEL,
            contents=[
                "Edit this image according to the user's instructions. "
                "Preserve the original subject unless asked to change it. "
                "Return the edited image.",
                img,
                "User instructions: " + prompt,
            ],
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"]
            ),
        )

        result = None
        for part in response.parts:
            if part.inline_data is not None:
                result = part.as_image()
                break

        if result is None:
            await status.edit_text(
                "ИИ не вернул изображение. Попробуй другое описание."
            )
            return

        output = BytesIO()
        result.save(output, format="PNG")
        output.seek(0)

        await update.message.reply_photo(
            photo=output,
            caption="Готово! 🖼"
        )

        context.user_data.pop("photo", None)
        await status.delete()

    except Exception as error:
        logger.exception("Image editing failed")
        await status.edit_text(
            "Ошибка обработки фотографии.\n"
            f"Подробности: {str(error)[:350]}"
        )


async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mode = context.user_data.get("mode")
    text = update.message.text

    if mode == "edit":
        await edit_photo(update, context, text)
    elif mode == "story":
        await update.message.reply_text(
            "🎬 Идея принята! Добавь подробности о героях и событиях."
        )
    elif mode == "image":
        await update.message.reply_text(
            "🎨 Описание принято! Укажи фон, персонажа и стиль."
        )
    else:
        await update.message.reply_text("Напиши /start и выбери режим.")


def main():
    if not TOKEN:
        raise RuntimeError("Не найден BOT_TOKEN.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.PHOTO, photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message))

    app.run_polling()


if __name__ == "__main__":
    main()
        
    
