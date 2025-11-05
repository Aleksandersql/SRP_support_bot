from aiogram import Router, types
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.auth import AuthService
from src.utils.keyboards import get_main_menu_keyboard, get_back_keyboard
from src.utils.states import AuthStates

router = Router()


@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext, db_session: AsyncSession):
    """Обработчик команды /start"""
    auth_service = AuthService(db_session)

    # Проверяем, активен ли пользователь
    is_active = await auth_service.is_user_active(message.from_user.id)
    is_admin = await auth_service.is_user_admin(message.from_user.id)

    if is_active:
        # Пользователь авторизован
        welcome_text = (
            f"👋 Добро пожаловать, {message.from_user.first_name}!\n\n"
            "🤖 Я - AI-помощник компании <b>StarRocks PRO</b>.\n\n"
            "🔧 <b>Мои возможности:</b>\n"
            "• Ответы на вопросы с использованием AI\n"
            "• Поиск в базе знаний компании\n"
            "• Поддержка по категориям вопросов\n"
            "• Профиль и статистика использования\n\n"
            "💡 <b>Совет:</b> Используйте категории для более точных ответов!"
        )

        await message.answer(welcome_text, reply_markup=get_main_menu_keyboard(is_admin))
        await state.clear()

    else:
        # Пользователь не авторизован
        auth_text = (
            "🔐 <b>Требуется авторизация</b>\n\n"
            "Для доступа к боту необходим ключ авторизации.\n\n"
            "📋 <b>Как получить доступ:</b>\n"
            "1. Обратитесь к администратору StarRocks PRO\n"
            "2. Получите уникальный токен доступа\n"
            "3. Отправьте токен в этом чате\n\n"
            "🔑 <b>Если у вас есть токен</b>, отправьте его сообщением ниже:"
        )

        await message.answer(auth_text, reply_markup=get_back_keyboard())
        await state.set_state(AuthStates.waiting_for_token)


@router.message(Command("help"))
async def cmd_help(message: types.Message, db_session: AsyncSession):
    """Обработчик команды /help"""
    auth_service = AuthService(db_session)
    is_active = await auth_service.is_user_active(message.from_user.id)
    is_admin = await auth_service.is_user_admin(message.from_user.id)

    help_text = (
        "🆘 <b>Помощь по боту StarRocks PRO</b>\n\n"

        "📋 <b>Основные команды:</b>\n"
        "/start - Начать работу\n"
        "/help - Эта справка\n"
        "/profile - Ваш профиль\n"
        "/stats - Статистика\n\n"

        "🎯 <b>Как задать вопрос:</b>\n"
        "1. Нажмите 'Задать вопрос'\n"
        "2. Выберите категорию\n"
        "3. Введите ваш вопрос\n"
        "4. Получите ответ от AI\n\n"

        "📚 <b>Категории вопросов:</b>\n"
        "• 🔧 Технические - про оборудование, настройки\n"
        "• 💰 Коммерческие - цены, условия, договоры\n"
        "• 🆘 Поддержка - проблемы, неисправности\n"
        "• 📋 Общие - информация о компании\n\n"

        "💡 <b>Для администраторов:</b>\n"
        "Используйте админ-панель для управления пользователями и токенами."
    )

    await message.answer(help_text, reply_markup=get_main_menu_keyboard(is_active and is_admin))


@router.message(Command("profile"))
async def cmd_profile(message: types.Message, db_session: AsyncSession):
    """Обработчик команды /profile"""
    auth_service = AuthService(db_session)

    # Проверяем активность пользователя
    if not await auth_service.is_user_active(message.from_user.id):
        await message.answer("❌ У вас нет доступа к этой команде.")
        return

    stats = await auth_service.get_user_stats(message.from_user.id)

    if not stats:
        await message.answer("❌ Не удалось загрузить профиль.")
        return

    # Форматируем даты
    from datetime import datetime
    reg_date = stats["registered_at"].strftime("%d.%m.%Y %H:%M") if stats["registered_at"] else "Неизвестно"
    last_activity = stats["last_activity"].strftime("%d.%m.%Y %H:%M") if stats["last_activity"] else "Неизвестно"

    profile_text = (
        f"👤 <b>Ваш профиль</b>\n\n"
        f"🆔 <b>ID:</b> {stats['user_id']}\n"
        f"👤 <b>Имя:</b> {stats['first_name']}\n"
        f"📛 <b>Username:</b> @{stats['username'] or 'не указан'}\n"
        f"📊 <b>Задано вопросов:</b> {stats['message_count']}\n"
        f"🎯 <b>Использовано токенов:</b> {stats['total_tokens_used']}\n"
        f"📅 <b>Зарегистрирован:</b> {reg_date}\n"
        f"🕒 <b>Последняя активность:</b> {last_activity}\n"
        f"🔑 <b>Статус:</b> {'✅ Активен' if stats['is_active'] else '❌ Неактивен'}\n"
        f"👑 <b>Роль:</b> {'👑 Администратор' if stats['is_admin'] else '👤 Пользователь'}"
    )

    await message.answer(profile_text)


@router.message(Command("stats"))
async def cmd_stats(message: types.Message, db_session: AsyncSession):
    """Обработчик команды /stats"""
    auth_service = AuthService(db_session)

    if not await auth_service.is_user_active(message.from_user.id):
        await message.answer("❌ У вас нет доступа к этой команде.")
        return

    from sqlalchemy import select, func
    from src.database.models.chat import ChatHistory

    # Получаем статистику пользователя
    result = await db_session.execute(
        select(func.count(ChatHistory.id)).where(ChatHistory.user_id == message.from_user.id)
    )
    user_questions = result.scalar() or 0

    # Получаем общую статистику
    result = await db_session.execute(select(func.count(ChatHistory.id)))
    total_questions = result.scalar() or 0

    result = await db_session.execute(
        select(func.count(ChatHistory.id)).where(ChatHistory.used_knowledge_base == True)
    )
    kb_questions = result.scalar() or 0

    stats_text = (
        f"📈 <b>Статистика использования</b>\n\n"
        f"👤 <b>Ваша статистика:</b>\n"
        f"• Задано вопросов: {user_questions}\n"
        f"• Использовано токенов: {await auth_service.get_user_token_usage(message.from_user.id)}\n\n"

        f"🌐 <b>Общая статистика бота:</b>\n"
        f"• Всего вопросов: {total_questions}\n"
        f"• С использованием БЗ: {kb_questions}\n"
        f"• Процент использования БЗ: {kb_questions / total_questions * 100 if total_questions > 0 else 0:.1f}%"
    )

    await message.answer(stats_text)