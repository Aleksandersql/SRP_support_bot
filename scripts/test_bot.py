import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.gigachat import GigaChatService
from src.services.knowledge_base import KnowledgeBaseService
from src.database.session import db_manager


async def test_gigachat():
    """Тестирование подключения к GigaChat"""
    print("🧪 Тестирование GigaChat...")
    service = GigaChatService()

    if await service.test_connection():
        print("✅ GigaChat: подключение успешно")

        # Тестовый запрос
        response = await service.get_response("Привет! Это тестовое сообщение.")
        if response["success"]:
            print("✅ GigaChat: тестовый запрос выполнен")
            print(f"📝 Ответ: {response['response'][:100]}...")
        else:
            print("❌ GigaChat: ошибка в тестовом запросе")
    else:
        print("❌ GigaChat: ошибка подключения")


async def test_knowledge_base():
    """Тестирование базы знаний"""
    print("\n🧪 Тестирование базы знаний...")
    service = KnowledgeBaseService()

    stats = service.get_collection_stats()
    if "error" in stats:
        print("❌ База знаний: ошибка при получении статистики")
    else:
        print(f"✅ База знаний: {stats['total_documents']} документов")

        # Тестовый поиск
        results = service.search_similar("компания StarRocks", n_results=2)
        print(f"✅ Тестовый поиск: найдено {len(results)} результатов")


async def test_database():
    """Тестирование базы данных"""
    print("\n🧪 Тестирование базы данных...")
    try:
        await db_manager.init()
        print("✅ База данных: подключение успешно")

        # Проверка существования таблиц
        from sqlalchemy import text
        async with db_manager.session_factory() as session:
            result = await session.execute(text("SELECT COUNT(*) FROM users"))
            count = result.scalar()
            print(f"✅ Таблицы: OK (пользователей: {count})")

    except Exception as e:
        print(f"❌ База данных: ошибка - {e}")


async def main():
    """Основная функция тестирования"""
    print("🚀 Запуск тестов StarRocks PRO Bot...")

    await test_database()
    await test_gigachat()
    await test_knowledge_base()

    print("\n✅ Все тесты завершены!")


if __name__ == "__main__":
    asyncio.run(main())