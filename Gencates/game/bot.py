import asyncio
import logging
import sys
import aiohttp

from os import getenv

from aiogram import Bot, Dispatcher, html
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

from django.conf import settings
from django.contrib.sessions.backends.db import SessionStore

TOKEN = settings.TELEGRAM_TOKEN
DOMAIN = 'https://www.genecats.com'  # Убедитесь, что этот домен настроен у BotFather

dp = Dispatcher()

@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    username = message.from_user.username
    telegram_user_id = message.from_user.id
    greeting_text = f"Hello, @{username}! Welcome to GeneCats."
    web_app_url = f'{DOMAIN}/api/game'
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text='Launch GeneCats',
                    web_app=WebAppInfo(url=web_app_url),
                )
            ]
        ]
    )
    await message.answer(greeting_text, reply_markup=markup)
    asyncio.create_task(save_user_data(telegram_user_id, username))

@dp.message(Command(commands=['secret']))
async def command_secret_handler(message: Message) -> None:
    secret_url = f'{DOMAIN}/secret_page'
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text='Open Secret Page',
                    web_app=WebAppInfo(url=secret_url),
                )
            ]
        ]
    )
    await message.answer("Access the secret page:", reply_markup=markup)

@dp.message(Command(commands=['check']))
async def command_check_handler(message: Message) -> None:
    check_url = f'{DOMAIN}/api/check_user_session'
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text='Check Authentication',
                    web_app=WebAppInfo(url=check_url),
                )
            ]
        ]
    )
    await message.answer("Check your authentication status:", reply_markup=markup)

async def save_user_data(telegram_user_id, username):
    url = f'{DOMAIN}/api/create_user_or_login/'
    username = username or "unknown_user"
    data = {
        'telegram_user_id': telegram_user_id,
        'username': username,
    }
    headers = {'Content-Type': 'application/json'}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers) as response:
                if response.status == 200:
                    print(f"User with ID {telegram_user_id} has been saved on the server.")
                else:
                    print(f"Failed to save user with ID {telegram_user_id}. Status code: {response.status}")
    except Exception as e:
        print(f"Error saving user with ID {telegram_user_id}: {str(e)}")

@dp.message()
async def echo_handler(message: Message) -> None:
    try:
        await message.send_copy(chat_id=message.chat.id)
    except TypeError:
        await message.answer("Nice try!")

async def main() -> None:
    session = AiohttpSession()
    bot = Bot(token=TOKEN, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    # And the run events dispatching
    await dp.start_polling(bot)

    await bot.session.close()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
