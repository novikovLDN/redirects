import asyncio
import logging
import os
import time
from collections import defaultdict

from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Rate limiter: 10 requests per 60 seconds per user per bot
RATE_LIMIT = 10
RATE_WINDOW = 60

# {bot_id: {user_id: [timestamps]}}
rate_limits: dict[int, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))


def is_rate_limited(bot_id: int, user_id: int) -> bool:
    now = time.time()
    timestamps = rate_limits[bot_id][user_id]
    # Remove old timestamps outside the window
    rate_limits[bot_id][user_id] = [t for t in timestamps if now - t < RATE_WINDOW]
    if len(rate_limits[bot_id][user_id]) >= RATE_LIMIT:
        return True
    rate_limits[bot_id][user_id].append(now)
    return False


MESSAGE_TEXT = (
    "Мы переехали!\n"
    "\n"
    "\n"
    "🚀 VPN с обходом РКН замедлений прямо в Telegram!\n"
    "\n"
    "• Много серверов\n"
    "• Безлимитный Тариф\n"
    "• Выгодная Цена\n"
    "\n"
    "Работает в любой точке мира! 👇"
)

BUTTON_URL = "https://t.me/atlassecure_bot?start=ref_UEGJ3A"

# Description shown when user opens bot chat for the first time (before /start)
BOT_DESCRIPTION = (
    "🚀 VPN с обходом РКН замедлений прямо в Telegram!\n"
    "\n"
    "• Много серверов\n"
    "• Безлимитный Тариф\n"
    "• Выгодная Цена\n"
    "\n"
    "Нажми Start чтобы узнать больше 👇"
)

# Short "About" text shown in the bot's profile
BOT_SHORT_DESCRIPTION = "🚀 VPN с обходом РКН замедлений — быстро, безлимитно, выгодно!"

KEYBOARD = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="Перейти 🚀", url=BUTTON_URL)]
    ]
)


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: types.Message, bot: Bot) -> None:
        bot_info = await bot.me()
        if is_rate_limited(bot_info.id, message.from_user.id):
            return
        await message.answer(MESSAGE_TEXT, reply_markup=KEYBOARD)

    # Ignore all other messages — no handler registered, so they are silently dropped

    return dp


async def setup_bot_profile(bot: Bot) -> None:
    """Set bot description and about text via Telegram API."""
    try:
        await bot.set_my_description(description=BOT_DESCRIPTION)
        await bot.set_my_short_description(short_description=BOT_SHORT_DESCRIPTION)
        logger.info(f"Bot profile updated successfully")
    except Exception as e:
        logger.warning(f"Failed to update bot profile: {e}")


async def run_bot(token: str, name: str, dp: Dispatcher) -> None:
    bot = Bot(token=token)
    bot_info = await bot.me()
    logger.info(f"Starting bot: {bot_info.username} ({name})")
    await setup_bot_profile(bot)
    try:
        await dp.start_polling(bot, polling_timeout=30)
    finally:
        await bot.session.close()


async def main() -> None:
    tokens: list[tuple[str, str]] = []
    for i in range(1, 7):
        env_name = f"BOT_TOKEN_{i}"
        token = os.environ.get(env_name)
        if token:
            tokens.append((token, env_name))
        else:
            logger.warning(f"{env_name} not set, skipping")

    if not tokens:
        logger.error("No bot tokens found. Set BOT_TOKEN_1 ... BOT_TOKEN_6 env vars.")
        return

    logger.info(f"Found {len(tokens)} bot token(s)")

    # Each bot needs its own Dispatcher instance
    tasks = []
    for token, name in tokens:
        dp = create_dispatcher()
        tasks.append(run_bot(token, name, dp))

    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
