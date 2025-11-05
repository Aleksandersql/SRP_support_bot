from aiogram import Router, types
from aiogram.filters import Command, Text
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
import secrets
import string

from src.services.auth import AuthService
from src.services.knowledge_base import KnowledgeBaseService
from src.utils.states import AdminStates
from src.utils.keyboards import (
    get_admin_keyboard,
    get_tokens_management_keyboard,
    get_users_management_keyboard,
    get_knowledge_base_keyboard,
    get_back_keyboard,
    get_token_duration_keyboard,
    get_token_type_keyboard,
    get_user_actions_keyboard,
    get_pagination_keyboard
)

router = Router()


# Фильтр для проверки администратора
def admin_filter(message: types.Message, db_session: AsyncSession) -> bool:
    """Фильтр для проверки прав администратора"""
    auth_service = AuthService(db_session)
    return message.from_user.id in config.bot.admin_ids


@router.message(Command("admin"))
@router.message(Text("👑 Админ панель"))
async def cmd_admin(message: types.Message, db_session: AsyncSession):
    """Главная админ панель"""
    if not await admin_filter(message, db_session):
        await message.answer("❌ У вас нет прав администратора.")
        return

    admin_text = (
        "👑 <b>Панель администратора StarRocks PRO Bot</b>\n\n"
        "📊 <b>Доступные разделы:</b>\n"
        "• 🔑 <b>Управление токенами</b> - создание, просмотр, удаление токенов\n"
        "• 👥 <b>Пользователи</b> - управление пользователями и их правами\n"
        "• 📊 <b>Статистика</b> - общая статистика использования бота\n"
        "• 📚 <b>База знаний</b> - управление знаниями и документами\n"
        "• ⚙️ <b>Настройки</b> - настройки системы\n\n"
        "💡 <b>Быстрые команды:</b>\n"
        "/admin_stats - общая статистика\n"
        "/admin_users - список пользователей\n"
        "/admin_tokens - управление токенами"
    )

    await message.answer(admin_text, reply_markup=get_admin_keyboard())


@router.message(Text("🔑 Управление токенами"))
async def manage_tokens(message: types.Message, db_session: AsyncSession):
    """Управление токенами доступа"""
    if not await admin_filter(message, db_session):
        return

    auth_service = AuthService(db_session)

    # Получаем статистику токенов
    tokens = await auth_service.get_admin_tokens(message.from_user.id, limit=5)
    active_tokens = [t for t in tokens if t.is_valid()]
    used_tokens = [t for t in tokens if t.is_used]

    tokens_text = (
        "🔑 <b>Управление токенами доступа</b>\n\n"
        f"📈 <b>Статистика:</b>\n"
        f"• Всего токенов: {len(tokens)}\n"
        f"• Активных: {len(active_tokens)}\n"
        f"• Использованных: {len(used_tokens)}\n\n"
        "🛠 <b>Доступные действия:</b>\n"
        "• <b>➕ Создать токен</b> - генерация нового токена\n"
        "• <b>📋 Список токенов</b> - просмотр всех токенов\n"
        "• <b>🔍 Поиск токена</b> - поиск по токенам\n"
        "• <b>🗑 Удалить токен</b> - удаление токенов\n"
        "• <b>📈 Статистика токенов</b> - детальная статистика"
    )

    await message.answer(tokens_text, reply_markup=get_tokens_management_keyboard())


@router.message(Text("➕ Создать токен"))
async def create_token_start(message: types.Message, state: FSMContext):
    """Начало создания токена"""
    token_types_text = (
        "🔐 <b>Создание нового токена</b>\n\n"
        "📋 <b>Выберите тип токена:</b>\n"
        "• 🔐 <b>Однократный</b> - можно использовать только один раз\n"
        "• 🔄 <b>Многократный</b> - можно использовать несколько раз\n\n"
        "💡 <b>Рекомендация:</b>\n"
        "Для обычных пользователей используйте однократные токены.\n"
        "Многократные подходят для интеграций или тестирования."
    )

    await message.answer(token_types_text, reply_markup=get_token_type_keyboard())
    await state.set_state(AdminStates.waiting_token_duration)


@router.callback_query(Text(startswith="token_type_"))
async def process_token_type(callback: types.CallbackQuery, state: FSMContext):
    """Обработка выбора типа токена"""
    token_type = callback.data.replace("token_type_", "")
    is_single_use = token_type == "single"

    await state.update_data({
        "token_type": token_type,
        "is_single_use": is_single_use
    })

    duration_text = (
        "⏰ <b>Выберите срок действия токена:</b>\n\n"
        "📅 <b>Доступные варианты:</b>\n"
        "• 1 день - для временного доступа\n"
        "• 7 дней - стандартный срок\n"
        "• 30 дней - для долгосрочного доступа\n"
        "• 90 дней - для партнеров\n"
        "• 365 дней - для сотрудников\n"
        "• Бессрочно - для системных целей\n\n"
        "⚠️ <b>Внимание:</b> Бессрочные токены следует использовать с осторожностью."
    )

    await callback.message.edit_text(duration_text, reply_markup=get_token_duration_keyboard())
    await callback.answer()


@router.callback_query(Text(startswith="token_duration_"))
async def process_token_duration(callback: types.CallbackQuery, state: FSMContext, db_session: AsyncSession):
    """Обработка выбора срока действия токена"""
    duration_str = callback.data.replace("token_duration_", "")
    days_valid = 0 if duration_str == "0" else int(duration_str)

    state_data = await state.get_data()
    is_single_use = state_data.get("is_single_use", True)

    # Создаем токен
    auth_service = AuthService(db_session)

    try:
        token_data = await auth_service.generate_token(
            admin_user_id=callback.from_user.id,
            days_valid=days_valid,
            max_uses=1 if is_single_use else 10,
            name=f"Токен {'однократный' if is_single_use else 'многократный'} на {days_valid} дней",
            description=f"Создан {datetime.now().strftime('%d.%m.%Y %H:%M')}",
            is_single_use=is_single_use
        )

        # Форматируем информацию о токене
        expires_text = "не ограничен" if days_valid == 0 else token_data["expires_at"].strftime("%d.%m.%Y %H:%M")
        type_text = "🔐 Однократный" if is_single_use else "🔄 Многократный"
        uses_text = "1 использование" if is_single_use else f"до {token_data['max_uses']} использований"

        token_info = (
            "✅ <b>Токен успешно создан!</b>\n\n"
            f"🔑 <b>Токен:</b> <code>{token_data['token']}</code>\n"
            f"📝 <b>Тип:</b> {type_text}\n"
            f"🎯 <b>Использования:</b> {uses_text}\n"
            f"📅 <b>Создан:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
            f"⏰ <b>Действует до:</b> {expires_text}\n\n"
            "⚠️ <b>ВАЖНО:</b>\n"
            "• Сохраните этот токен в надежном месте\n"
            "• Токен будет показан только один раз\n"
            "• Для безопасности перешлите токен пользователю через безопасный канал\n\n"
            "📋 <b>Инструкция для пользователя:</b>\n"
            "1. Откройте бот @starrocks_pro_bot\n"
            "2. Нажмите /start\n"
            "3. Отправьте этот токен сообщением"
        )

        await callback.message.edit_text(token_info)

    except Exception as e:
        await callback.message.edit_text(
            f"❌ <b>Ошибка при создании токена:</b>\n{str(e)}"
        )

    await state.clear()
    await callback.answer()


@router.message(Text("📋 Список токенов"))
async def list_tokens(message: types.Message, db_session: AsyncSession):
    """Показать список токенов"""
    if not await admin_filter(message, db_session):
        return

    auth_service = AuthService(db_session)
    tokens = await auth_service.get_admin_tokens(message.from_user.id, limit=10)

    if not tokens:
        await message.answer("📭 У вас нет созданных токенов.")
        return

    tokens_text = "📋 <b>Последние созданные токены:</b>\n\n"

    for i, token in enumerate(tokens, 1):
        status = "✅ Активен" if token.is_valid() else "❌ Неактивен"
        used_by = f"@{token.user.username}" if token.user and token.user.username else "Не использован"
        expires = token.expires_at.strftime("%d.%m.%Y") if token.expires_at else "Бессрочно"

        tokens_text += (
            f"{i}. <code>{token.token[:8]}...{token.token[-4:]}</code>\n"
            f"   ┣ Статус: {status}\n"
            f"   ┣ Пользователь: {used_by}\n"
            f"   ┣ Использований: {token.use_count}\n"
            f"   ┣ Создан: {token.created_at.strftime('%d.%m.%Y')}\n"
            f"   ┗ Действует до: {expires}\n\n"
        )

    await message.answer(tokens_text)


@router.message(Text("👥 Пользователи"))
async def manage_users(message: types.Message, db_session: AsyncSession):
    """Управление пользователями"""
    if not await admin_filter(message, db_session):
        return

    from sqlalchemy import select, func
    from src.database.models.user import User

    # Получаем статистику пользователей
    result = await db_session.execute(select(func.count(User.id)))
    total_users = result.scalar() or 0

    result = await db_session.execute(select(func.count(User.id)).where(User.is_active == True))
    active_users = result.scalar() or 0

    result = await db_session.execute(select(func.count(User.id)).where(User.is_admin == True))
    admin_users = result.scalar() or 0

    users_text = (
        "👥 <b>Управление пользователями</b>\n\n"
        f"📈 <b>Статистика:</b>\n"
        f"• Всего пользователей: {total_users}\n"
        f"• Активных: {active_users}\n"
        f"• Неактивных: {total_users - active_users}\n"
        f"• Администраторов: {admin_users}\n\n"
        "🛠 <b>Доступные действия:</b>\n"
        "• <b>📊 Общая статистика</b> - детальная статистика\n"
        "• <b>👤 Поиск пользователя</b> - поиск по ID или username\n"
        "• <b>✅ Активировать</b> - активация пользователя\n"
        "• <b>❌ Деактивировать</b> - деактивация пользователя\n"
        "• <b>👑 Назначить админа</b> - выдача прав администратора"
    )

    await message.answer(users_text, reply_markup=get_users_management_keyboard())


@router.message(Text("📊 Статистика"))
async def show_stats(message: types.Message, db_session: AsyncSession):
    """Показать общую статистику"""
    if not await admin_filter(message, db_session):
        return

    from sqlalchemy import select, func
    from src.database.models.user import User
    from src.database.models.chat import ChatHistory
    from src.database.models.token import AuthToken

    # Получаем статистику пользователей
    result = await db_session.execute(select(func.count(User.id)))
    total_users = result.scalar() or 0

    result = await db_session.execute(select(func.count(User.id)).where(User.is_active == True))
    active_users = result.scalar() or 0

    # Статистика чата
    result = await db_session.execute(select(func.count(ChatHistory.id)))
    total_questions = result.scalar() or 0

    result = await db_session.execute(
        select(func.count(ChatHistory.id)).where(ChatHistory.used_knowledge_base == True)
    )
    kb_questions = result.scalar() or 0

    result = await db_session.execute(select(func.sum(ChatHistory.gigachat_usage_tokens)))
    total_tokens = result.scalar() or 0

    # Статистика по категориям
    result = await db_session.execute(
        select(ChatHistory.category, func.count(ChatHistory.id))
        .where(ChatHistory.category.isnot(None))
        .group_by(ChatHistory.category)
    )
    category_stats = result.all()

    # Статистика токенов
    result = await db_session.execute(select(func.count(AuthToken.id)))
    total_tokens_created = result.scalar() or 0

    result = await db_session.execute(select(func.count(AuthToken.id)).where(AuthToken.is_used == True))
    used_tokens = result.scalar() or 0

    stats_text = (
        "📈 <b>Общая статистика бота</b>\n\n"

        "👥 <b>Пользователи:</b>\n"
        f"• Всего пользователей: {total_users}\n"
        f"• Активных: {active_users}\n"
        f"• Неактивных: {total_users - active_users}\n\n"

        "💬 <b>Активность:</b>\n"
        f"• Всего вопросов: {total_questions}\n"
        f"• С использованием БЗ: {kb_questions}\n"
        f"• Процент использования БЗ: {kb_questions / total_questions * 100 if total_questions > 0 else 0:.1f}%\n"
        f"• Использовано токенов GigaChat: {total_tokens:,}\n\n"

        "🏷 <b>Категории вопросов:</b>\n"
    )

    for category, count in category_stats:
        percentage = count / total_questions * 100 if total_questions > 0 else 0
        stats_text += f"• {category}: {count} ({percentage:.1f}%)\n"

    stats_text += f"\n🔑 <b>Токены доступа:</b>\n"
    stats_text += f"• Создано токенов: {total_tokens_created}\n"
    stats_text += f"• Использовано: {used_tokens}\n"
    stats_text += f"• Не использовано: {total_tokens_created - used_tokens}"

    await message.answer(stats_text)


@router.message(Text("📚 База знаний"))
async def manage_knowledge_base(message: types.Message, db_session: AsyncSession):
    """Управление базой знаний"""
    if not await admin_filter(message, db_session):
        return

    kb_service = KnowledgeBaseService()
    stats = kb_service.get_collection_stats()

    if "error" in stats:
        kb_text = "❌ <b>Ошибка при получении статистики базы знаний:</b>\n" + stats["error"]
    else:
        kb_text = (
            "📚 <b>Управление базой знаний</b>\n\n"
            f"📊 <b>Статистика:</b>\n"
            f"• Документов в базе: {stats.get('total_documents', 0)}\n"
            f"• Категории: {', '.join(stats.get('categories', [])) or 'Нет категорий'}\n"
            f"• Модель эмбеддингов: {stats.get('embedding_model', 'Неизвестно')}\n\n"
            "🛠 <b>Доступные действия:</b>\n"
            "• <b>📤 Добавить документ</b> - добавление новых документов\n"
            "• <b>🔍 Поиск в БЗ</b> - тестовый поиск в базе знаний\n"
            "• <b>📈 Статистика БЗ</b> - детальная статистика\n"
            "• <b>🧹 Очистка БЗ</b> - удаление документов"
        )

    await message.answer(kb_text, reply_markup=get_knowledge_base_keyboard())


@router.message(Text("⚙️ Настройки"))
async def admin_settings(message: types.Message, db_session: AsyncSession):
    """Настройки системы"""
    if not await admin_filter(message, db_session):
        return

    settings_text = (
        "⚙️ <b>Настройки системы</b>\n\n"
        "🔧 <b>Текущие настройки:</b>\n"
        f"• Администраторы: {len(config.bot.admin_ids)} пользователей\n"
        f"• Лимит запросов: {config.bot.rate_limit} сек/запрос\n"
        f"• Модель GigaChat: {config.gigachat.model}\n"
        f"• Модель эмбеддингов: {config.knowledge_base.embedding_model}\n\n"
        "🛠 <b>Доступные настройки:</b>\n"
        "• Настройки безопасности\n"
        "• Лимиты использования\n"
        "• Интеграции с внешними сервисами\n"
        "• Резервное копирование\n\n"
        "💡 <b>Для изменения настроек</b> отредактируйте файл конфигурации .env"
    )

    await message.answer(settings_text)


@router.message(Text("⬅️ В админку"))
async def back_to_admin(message: types.Message, state: FSMContext):
    """Возврат в админ панель"""
    await state.clear()
    await cmd_admin(message, message.bot.get("db_session"))