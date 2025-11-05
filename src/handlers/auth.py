from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.auth import AuthService
from src.utils.states import AuthStates
from src.utils.keyboards import get_main_menu_keyboard, get_back_keyboard

router = Router()


@router.message(AuthStates.waiting_for_token)
async def process_token(message: types.Message, state: FSMContext, db_session: AsyncSession):
    """Обработка введенного токена"""
    token = message.text.strip()

    # Проверяем базовую валидность токена
    if len(token) != 32 or not token.isalnum():
        await message.answer(
            "❌ <b>Неверный формат токена</b>\n\n"
            "Токен должен состоять из 32 буквенно-цифровых символов.\n"
            "Пожалуйста, проверьте и попробуйте еще раз:",
            reply_markup=get_back_keyboard()
        )
        return

    auth_service = AuthService(db_session)
    telegram_user_data = {
        "id": message.from_user.id,
        "username": message.from_user.username,
        "first_name": message.from_user.first_name,
        "last_name": message.from_user.last_name
    }

    if await auth_service.validate_token(token, telegram_user_data):
        # Успешная аутентификация
        user_stats = await auth_service.get_user_stats(message.from_user.id)

        success_text = (
            "✅ <b>Токен принят!</b>\n\n"
            f"👋 Добро пожаловать, {message.from_user.first_name}!\n\n"
            "🎯 <b>Теперь вам доступны:</b>\n"
            "• Задавание вопросов AI-помощнику\n"
            "• Поиск в базе знаний компании\n"
            "• Разделенные по категориям ответы\n"
            "• Личный профиль и статистика\n\n"
            "💡 <b>Совет:</b> Используйте категории для более точных ответов!"
        )

        await message.answer(success_text, reply_markup=get_main_menu_keyboard(False))
        await state.set_state(AuthStates.token_verified)

    else:
        # Неудачная аутентификация
        error_text = (
            "❌ <b>Неверный или недействительный токен</b>\n\n"
            "Возможные причины:\n"
            "• Токен уже использован\n"
            "• Срок действия истек\n"
            "• Токен отозван администратором\n"
            "• Ошибка ввода\n\n"
            "🔑 <b>Что делать:</b>\n"
            "1. Проверьте правильность ввода токена\n"
            "2. Обратитесь к администратору для получения нового токена\n"
            "3. Попробуйте ввести токен еще раз:"
        )

        await message.answer(error_text, reply_markup=get_back_keyboard())


@router.message(lambda message: message.text == "⬅️ Назад")
async def back_to_start(message: types.Message, state: FSMContext):
    """Обработка кнопки Назад"""
    await cmd_start(message, state, message.bot.get("db_session"))