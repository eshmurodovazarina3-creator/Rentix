from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
import asyncio
import django
import os
import sys

# -----------------------------
# 1. Add the Django project root to PYTHONPATH
# -----------------------------
# Assuming this file is in ../bot/bot.py relative to your project root
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'RentIx'))
sys.path.append(project_root)

# -----------------------------
# 2. Setup Django
# -----------------------------
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'RentIx.settings')
django.setup()

# -----------------------------
# 3. Import your model  
# -----------------------------
from User.models import User

API_TOKEN = "7820267802:AAEfk-ZUybJ7-KQ25ynN-dDAV9fVdFRFNaU"

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# Start command handler
@dp.message(Command("start"))
async def start_command(message: types.Message):
    # Create keyboard with request_contact button
    contact_button = KeyboardButton(text="📱 Send phone number", request_contact=True)
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[contact_button]], resize_keyboard=True, one_time_keyboard=True
    )

    username = message.from_user.username or "No username"
    await message.answer(
        f"Hello, {username}!\nPlease share your phone number:",
        reply_markup=keyboard
    )

# Handle contact info
@dp.message(lambda msg: msg.contact is not None)
async def handle_contact(message: types.Message):
    phone = message.contact.phone_number
    tg_nick = message.from_user.username or "No username"
    telegram_id = message.from_user.id

    user, created = User.objects.update_or_create(
        telegram_id=telegram_id,
        defaults={
            "phone": phone,
            "tg_nick": tg_nick,
        }
    )

    if created:
        text = "✅ You have been registered successfully!"
    else:
        text = "🔁 Your info has been updated!"

    await message.answer(
        f"{text}\n\n👤 Name: {user.full_name}\n📞 Phone: {user.phone}",
        reply_markup=types.ReplyKeyboardRemove()
    )

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
