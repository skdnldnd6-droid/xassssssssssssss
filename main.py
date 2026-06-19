"""Davomat Bot — Asosiy fayl"""
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, SUPER_ADMIN_ID
from database import init_db
from handlers import router

logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN topilmadi!")
        return

    # Database ishga tushirish
    init_db()
    logger.info("Ma'lumotlar bazasi tayyor.")

    # Bot va Dispatcher
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    # Bot ma'lumotlari
    bot_info = await bot.get_me()
    logger.info(f"Bot ishga tushdi: @{bot_info.username} | ID: {bot_info.id}")
    logger.info(f"Bosh Admin ID: {SUPER_ADMIN_ID}")

    # Bosh adminga xabar
    try:
        await bot.send_message(
            SUPER_ADMIN_ID,
            f"✅ Bot ishga tushdi!\n"
            f"🤖 @{bot_info.username}\n"
            f"👑 Bosh Admin: Siz\n\n"
            f"Asosiy menyuni ochish uchun /start bosing."
        )
    except Exception:
        pass

    logger.info("Polling boshlanmoqda...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
