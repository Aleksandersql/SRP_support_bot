from sqlalchemy import Column, BigInteger, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from src.database.base import Base
from datetime import datetime, timedelta


class AuthToken(Base):
    __tablename__ = "auth_tokens"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    token = Column(String(64), unique=True, nullable=False, index=True)

    # Внешние ключи
    user_id = Column(BigInteger, ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)
    created_by_admin_id = Column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)

    # Метаданные токена
    name = Column(String(100), nullable=True)  # Человеко-читаемое название
    description = Column(Text, nullable=True)  # Описание назначения

    # Статусы и флаги
    is_used = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_single_use = Column(Boolean, default=True, nullable=False)

    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    deactivated_at = Column(DateTime(timezone=True), nullable=True)

    # Ограничения использования
    max_uses = Column(Integer, nullable=True)  # Максимальное количество использований
    use_count = Column(Integer, default=0, nullable=False)  # Текущее количество использований

    # Связи
    user = relationship("User", foreign_keys=[user_id], back_populates="tokens")
    admin = relationship("User", foreign_keys=[created_by_admin_id], back_populates="created_tokens")

    def __repr__(self):
        return f"<AuthToken(id={self.id}, token={self.token[:8]}..., is_used={self.is_used})>"

    def is_valid(self):
        """Проверка валидности токена"""
        now = datetime.now()

        # Базовые проверки
        if not self.is_active:
            return False

        if self.is_single_use and self.is_used:
            return False

        # Проверка срока действия
        if self.expires_at and self.expires_at < now:
            return False

        # Проверка максимального количества использований
        if self.max_uses and self.use_count >= self.max_uses:
            return False

        return True

    def mark_as_used(self, user_id: int):
        """Пометить токен как использованный"""
        self.is_used = True
        self.user_id = user_id
        self.used_at = datetime.now()
        self.use_count += 1

    def deactivate(self):
        """Деактивировать токен"""
        self.is_active = False
        self.deactivated_at = datetime.now()