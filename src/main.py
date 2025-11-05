import asyncio
import logging
import sys
from contextlib import asynccontextmanager

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from redis.asyncio import Redis

# Упрощенные импорты благодаря __init__.py
from src.config import config
from src.database import db_manager
from src.handlers import routers
from src.middlewares import DbSessionMiddleware, AuthMiddleware, ThrottlingMiddleware
from src.utils.logger import setup_logging

# Настройка логирования
logger = setup_logging()


@asynccontextmanager
async def lifespan(dp: Dispatcher):
    """Управление жизненным циклом приложения"""
    # Startup
    logger.info("Starting bot...")

    # Инициализация подключений
    await db_manager.init()

    # Тестирование подключения к GigaChat
    from src.services import GigaChatService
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

    # Подключение роутеров (теперь одним списком)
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