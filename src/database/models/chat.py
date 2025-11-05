from sqlalchemy import Column, BigInteger, Text, String, DateTime, ForeignKey, Boolean, Integer, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from src.database.base import Base


class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    # Внешние ключи
    user_id = Column(BigInteger, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)

    # Данные сообщения
    category = Column(String(50), nullable=True, index=True)
    user_message = Column(Text, nullable=False)
    bot_response = Column(Text, nullable=False)

    # Флаги использования
    used_knowledge_base = Column(Boolean, default=False, nullable=False)
    used_gigachat = Column(Boolean, default=True, nullable=False)

    # Метаданные GigaChat
    gigachat_usage_tokens = Column(Integer, nullable=True)
    gigachat_model = Column(String(50), nullable=True)
    gigachat_response_time = Column(Float, nullable=True)  # В секундах

    # Рейтинг ответа (пользовательская оценка)
    user_rating = Column(Integer, nullable=True)  # 1-5 звезд
    user_feedback = Column(Text, nullable=True)

    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    # Связи
    user = relationship("User", back_populates="chat_history")

    def __repr__(self):
        return f"<ChatHistory(id={self.id}, user_id={self.user_id}, category={self.category})>"