from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from typing import Callable, Dict, Any, Awaitable
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.auth import AuthService


class AuthMiddleware(BaseMiddleware):
    async def __call__(
            self,
            handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
            event: Message | CallbackQuery,
            data: Dict[str, Any]
    ) -> Any:
        # Получаем сессию БД из данных
        db_session: AsyncSession = data["db_session"]

        # Создаем сервис аутентификации
        auth_service = AuthService(db_session)

        # Проверяем тип события
        if isinstance(event, Message):
            user_id = event.from_user.id
            telegram_user_data = {
                "id": event.from_user.id,
                "username": event.from_user.username,
                "first_name": event.from_user.first_name,
                "last_name": event.from_user.last_name
            }
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id
            telegram_user_data = {
                "id": event.from_user.id,
                "username": event.from_user.username,
                "first_name": event.from_user.first_name,
                "last_name": event.from_user.last_name
            }
        else:
            # Если тип события не поддерживается, пропускаем
            return await handler(event, data)

        # Проверяем активность пользователя
        is_active = await auth_service.is_user_active(user_id)
        is_admin = await auth_service.is_user_admin(user_id)

        # Добавляем информацию о пользователе в data
        data["user_id"] = user_id
        data["is_active_user"] = is_active
        data["is_admin_user"] = is_admin
        data["auth_service"] = auth_service

        # Если пользователь не активен и это не команда /start или ввод токена
        if not is_active:
            if isinstance(event, Message):
                if (event.text and
                        not event.text.startswith('/start') and
                        not event.text.startswith('/auth') and
                        len(event.text.strip()) != 32):  # Длина токена

                    await event.answer(
                        "❌ У вас нет доступа к боту.\n\n"
                        "Пожалуйста, отправьте токен доступа, который вы получили от администратора, "
                        "или воспользуйтесь командой /start для начала работы."
                    )
                    return

        # Обновляем время последней активности
        if is_active:
            user = await auth_service.get_user_by_telegram_id(user_id)
            if user:
                user.last_activity = data["event_update"].event.datetime

        return await handler(event, data)