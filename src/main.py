import asyncio
import logging
import sys
from contextlib import asynccontextmanager

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from redis.asyncio import Redis

from src.config.settings import config
from src.database.session import db_manager
from src.handlers import start, auth, chat, admin, common
from src.middlewares.auth import AuthMiddleware
from src.middlewares.db import DbSessionMiddleware
from src.middlewares.throttling import ThrottlingMiddleware

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("bot.log", encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(dp: Dispatcher):
    """Управление жизненным циклом приложения"""
    # Startup
    logger.info("Starting bot...")

    # Инициализация подключений
    await db_manager.init()

    # Тестирование подключения к GigaChat
    from src.services.gigachat import GigaChatService
    giga_service = GigaChatService()
    if await giga_service.test_connection():
        logger.info("✅ GigaChat connection: OK")
    else:
        logger.error("❌ GigaChat connection: FAILED")

    yield

    # Shutdown
    logger.info("Shutting down bot...")
    await db_manager.close()


async def main():
    """Основная функция запуска бота"""

    # Инициализация бота с настройками по умолчанию
    bot = Bot(
        token=config.bot.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    # Инициализация Redis для FSM
    redis = Redis.from_url(config.redis.url)
    storage = RedisStorage(redis=redis)

    # Создание диспетчера
    dp = Dispatcher(storage=storage, lifespan=lifespan)

    # Подключение middleware
    dp.update.middleware(DbSessionMiddleware(db_manager))
    dp.message.middleware(AuthMiddleware())
    dp.message.middleware(ThrottlingMiddleware())

    # Подключение роутеров
    routers = [
        start.router,
        auth.router,
        chat.router,
        common.router,
    ]

    # Добавляем админские роутеры только если есть админы
    if config.bot.admin_ids:
        routers.append(admin.router)

    for router in routers:
        dp.include_router(router)

    # Запуск поллинга
    logger.info("Bot started successfully!")

    try:
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
            close_bot_session=True
        )
    except Exception as e:
        logger.error(f"Bot stopped with error: {e}")
        raise
    finally:
        await redis.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)