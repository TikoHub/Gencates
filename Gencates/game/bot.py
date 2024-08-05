import asyncio
import logging
import sys
import aiohttp

from aiogram import Bot, Dispatcher, html, types
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

TOKEN = '7152824907:AAEIhNBLyr-Bu-9jcn5zblHZuli-XZmv8uw'
WEB_APP_URL = 'https://genecats.com'
CHANNEL_URL = 'https://t.me/GeneCats'

GENECATS_RU_URL = 'https://genecats.com/api/index_ru'
GENECATS_ENG_URL = 'https://genecats.com/api/index'


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

dp = Dispatcher()


@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    telegram_user_id = message.from_user.id
    username = message.from_user.username
    ref_id = message.text.split()[1] if len(message.text.split()) > 1 else None

    logger.info(f"Received /start command from {username} with ref_id {ref_id}")

    web_app_url = f'{WEB_APP_URL}/api/create_user_or_login?telegram_user_id={telegram_user_id}&username={username}'

    if ref_id:
        web_app_url = f'{web_app_url}&referral_code={ref_id}'
        await save_user_data(telegram_user_id, username, ref_id)
    else:
        user_profile = await get_user_profile(telegram_user_id)
        if user_profile and user_profile['referral_code']:
            ref_id = user_profile['referral_code']
            web_app_url = f'{web_app_url}&referral_code={ref_id}'

    greeting_text = f"""
    🐯Салюты, Котик!
    Жми кнопку “Play ” - получи кошачий бонус еще до старта игры GeneCats. 
    📱Почувствуй себя настоящим экспертом в области селекционирования. 
    🎁Приглашай своих друзей - получи еще больше котиков и монеток!!
    🍀Удачи!
    """

    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text='GeneCats Ru', url=GENECATS_RU_URL),
                InlineKeyboardButton(text='GeneCats Eng', url=GENECATS_ENG_URL)
            ],
            [
                InlineKeyboardButton(text='Join to Channel', url=CHANNEL_URL),
                InlineKeyboardButton(text='Play', web_app=WebAppInfo(url=web_app_url))
            ]
        ]
    )

    await message.answer(greeting_text, reply_markup=markup)


async def save_user_data(telegram_user_id, username, ref_id):
    url = f'{WEB_APP_URL}/api/create_user_or_login/'
    username = username or "unknown_user"
    data = {
        'telegram_user_id': telegram_user_id,
        'username': username,
        'referral_code': ref_id,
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


async def get_user_profile(telegram_user_id):
    url = f'{WEB_APP_URL}/api/get_user_profile/{telegram_user_id}/'
    headers = {'Content-Type': 'application/json'}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    print(f"Failed to get user profile with ID {telegram_user_id}. Status code: {response.status}")
                    return None
    except Exception as e:
        print(f"Error getting user profile with ID {telegram_user_id}: {str(e)}")
        return None


@dp.message()
async def echo_handler(message: Message) -> None:
    try:
        await message.send_copy(chat_id=message.chat.id)
    except TypeError:
        await message.answer("Nice try!")


async def main() -> None:
    session = AiohttpSession()
    bot = Bot(token=TOKEN, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    await dp.start_polling(bot)

    await bot.session.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())
