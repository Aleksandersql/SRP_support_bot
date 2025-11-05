import secrets
import string
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from src.database.models.user import User
from src.database.models.token import AuthToken


class AuthService:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session

    async def generate_token(
            self,
            admin_user_id: int,
            days_valid: int = 30,
            max_uses: Optional[int] = None,
            name: Optional[str] = None,
            description: Optional[str] = None,
            is_single_use: bool = True
    ) -> Dict[str, Any]:
        """
        Генерация токена с расширенными параметрами
        """
        # Генерация криптографически безопасного токена
        alphabet = string.ascii_letters + string.digits
        token = ''.join(secrets.choice(alphabet) for _ in range(32))

        # Расчет времени истечения
        expires_at = datetime.now() + timedelta(days=days_valid)

        # Проверка существования администратора
        admin_result = await self.db.execute(
            select(User).where(User.user_id == admin_user_id)
        )
        admin = admin_result.scalar_one_or_none()

        if not admin or not admin.is_admin:
            raise ValueError("Пользователь не является администратором")

        # Создание токена
        auth_token = AuthToken(
            token=token,
            created_by_admin_id=admin_user_id,
            name=name,
            description=description,
            expires_at=expires_at,
            max_uses=max_uses,
            is_single_use=is_single_use
        )

        self.db.add(auth_token)
        await self.db.commit()

        return {
            "token": token,
            "expires_at": expires_at,
            "max_uses": max_uses,
            "name": name,
            "is_single_use": is_single_use
        }

    async def validate_token(self, token: str, telegram_user_data: Dict[str, Any]) -> bool:
        """
        Валидация токена и создание/активация пользователя
        """
        # Поиск токена
        result = await self.db.execute(
            select(AuthToken).where(AuthToken.token == token)
        )
        auth_token = result.scalar_one_or_none()

        if not auth_token or not auth_token.is_valid():
            return False

        # Поиск существующего пользователя
        user_result = await self.db.execute(
            select(User).where(User.user_id == telegram_user_data["id"])
        )
        user = user_result.scalar_one_or_none()

        if user:
            # Активация существующего пользователя
            user.is_active = True
            user.is_verified = True
            user.verified_at = datetime.now()
            user.last_activity = datetime.now()

            # Обновление данных из Telegram
            user.username = telegram_user_data.get("username")
            user.first_name = telegram_user_data.get("first_name")
            user.last_name = telegram_user_data.get("last_name")
        else:
            # Создание нового пользователя
            user = User(
                user_id=telegram_user_data["id"],
                username=telegram_user_data.get("username"),
                first_name=telegram_user_data.get("first_name", ""),
                last_name=telegram_user_data.get("last_name"),
                is_verified=True,
                verified_at=datetime.now(),
                last_activity=datetime.now()
            )
            self.db.add(user)

        # Помечаем токен как использованный
        auth_token.mark_as_used(user.user_id)

        await self.db.commit()
        return True

    async def get_user_by_telegram_id(self, telegram_user_id: int) -> Optional[User]:
        """Получение пользователя по Telegram ID"""
        result = await self.db.execute(
            select(User).where(User.user_id == telegram_user_id)
        )
        return result.scalar_one_or_none()

    async def is_user_active(self, telegram_user_id: int) -> bool:
        """Проверка активности пользователя"""
        user = await self.get_user_by_telegram_id(telegram_user_id)
        return user is not None and user.is_active

    async def is_user_admin(self, telegram_user_id: int) -> bool:
        """Проверка прав администратора"""
        user = await self.get_user_by_telegram_id(telegram_user_id)
        return user is not None and user.is_admin

    async def get_user_stats(self, telegram_user_id: int) -> Dict[str, Any]:
        """Получение статистики пользователя"""
        user = await self.get_user_by_telegram_id(telegram_user_id)
        if not user:
            return {}

        # Получение количества сообщений
        from src.database.models.chat import ChatHistory
        result = await self.db.execute(
            select(func.count(ChatHistory.id)).where(ChatHistory.user_id == telegram_user_id)
        )
        message_count = result.scalar() or 0

        return {
            "user_id": user.user_id,
            "username": user.username,
            "first_name": user.first_name,
            "is_active": user.is_active,
            "is_admin": user.is_admin,
            "message_count": message_count,
            "total_tokens_used": user.total_tokens_used,
            "registered_at": user.registered_at,
            "last_activity": user.last_activity
        }

    async def get_admin_tokens(self, admin_user_id: int, limit: int = 50) -> List[AuthToken]:
        """Получение токенов администратора"""
        result = await self.db.execute(
            select(AuthToken)
            .where(AuthToken.created_by_admin_id == admin_user_id)
            .order_by(AuthToken.created_at.desc())
            .limit(limit)
        )
        return result.scalars().all()

    async def revoke_token(self, token_id: int, admin_user_id: int) -> bool:
        """Отзыв токена администратором"""
        result = await self.db.execute(
            select(AuthToken).where(
                and_(
                    AuthToken.id == token_id,
                    AuthToken.created_by_admin_id == admin_user_id
                )
            )
        )
        token = result.scalar_one_or_none()

        if token:
            token.deactivate()
            await self.db.commit()
            return True

        return False

    async def cleanup_expired_tokens(self) -> int:
        """Очистка просроченных токенов"""
        result = await self.db.execute(
            select(AuthToken).where(
                and_(
                    AuthToken.expires_at < datetime.now(),
                    AuthToken.is_active == True
                )
            )
        )
        expired_tokens = result.scalars().all()

        for token in expired_tokens:
            token.deactivate()

        await self.db.commit()
        return len(expired_tokens)