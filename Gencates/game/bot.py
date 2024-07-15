import asyncio
import logging
import sys
import aiohttp

from os import getenv

from aiogram import Bot, Dispatcher, html, types
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, LoginUrl

TOKEN = '7152824907:AAEIhNBLyr-Bu-9jcn5zblHZuli-XZmv8uw'
WEB_APP_URL = 'https://genecats.com'
CHANNEL_URL = 'https://t.me/GeneCats'

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

dp = Dispatcher()

@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    username = message.from_user.username
    telegram_user_id = message.from_user.id
    ref_id = message.text.split()[1] if len(message.text.split()) > 1 else None  # Получаем реферальный ID

    logger.info(f"Received /start command from {username} with ref_id {ref_id}")

    greeting_text = f"Hello, @{username}! Welcome to GeneCats."
    web_app_url = f'{WEB_APP_URL}/api/create_user_or_login?telegram_user_id={telegram_user_id}&username={username}'
    if ref_id:
        web_app_url = f'{web_app_url}&referral_code={ref_id}'

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text='Launch GeneCats',
                    web_app=WebAppInfo(url=web_app_url),
                )
            ],
            [
                InlineKeyboardButton(
                    text='Subscribe to Channel',
                    url=CHANNEL_URL 
                )
            ]
        ]
    )
    await message.answer(greeting_text, reply_markup=markup)


@dp.message(Command(commands=['secret']))
async def command_secret_handler(message: Message) -> None:
    secret_url = f'{WEB_APP_URL}/secret_page'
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
    check_url = f'{WEB_APP_URL}/api/check_user_session/'
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text='Check User Session',
                    web_app=WebAppInfo(url=check_url),
                )
            ]
        ]
    )
    await message.answer("Check user session:", reply_markup=markup)


async def save_user_data(telegram_user_id, username):
    url = f'{WEB_APP_URL}/api/create_user_or_login/'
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
