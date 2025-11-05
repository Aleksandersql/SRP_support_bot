from sqlalchemy import Column, BigInteger, String, Boolean, DateTime, Text, Integer
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from src.database.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, unique=True, nullable=False, index=True)  # Telegram user_id
    username = Column(String(100), nullable=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)

    # Статусы и флаги
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)

    # Статистика и метрики
    message_count = Column(Integer, default=0, nullable=False)
    total_tokens_used = Column(BigInteger, default=0, nullable=False)
    last_question = Column(Text, nullable=True)

    # Временные метки
    registered_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_activity = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)

    # Связи
    tokens = relationship("AuthToken", back_populates="user", foreign_keys="AuthToken.user_id")
    created_tokens = relationship("AuthToken", back_populates="admin", foreign_keys="AuthToken.created_by_admin_id")
    chat_history = relationship("ChatHistory", back_populates="user")

    def __repr__(self):
        return f"<User(id={self.id}, user_id={self.user_id}, username=@{self.username})>"

    def to_dict(self):
        """Конвертация в словарь для JSON-ответов"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "is_active": self.is_active,
            "is_admin": self.is_admin,
            "is_verified": self.is_verified,
            "message_count": self.message_count,
            "registered_at": self.registered_at.isoformat() if self.registered_at else None,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None
        }