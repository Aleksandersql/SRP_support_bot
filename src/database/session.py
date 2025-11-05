from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from src.config.settings import config


class DatabaseManager:
    def __init__(self):
        self.engine = create_async_engine(
            config.database.url,
            echo=config.database.echo,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True
        )
        self.session_factory = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False
        )

    async def get_session(self) -> AsyncSession:
        """Получение асинхронной сессии"""
        async with self.session_factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()


# Глобальный экземпляр менеджера БД
db_manager = DatabaseManager()