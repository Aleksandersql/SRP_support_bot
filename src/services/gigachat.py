import asyncio
import time
from typing import Optional, Dict, Any
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
from src.config.settings import config


class GigaChatService:
    def __init__(self):
        self.credentials = config.gigachat.credentials
        self.verify_ssl = config.gigachat.verify_ssl
        self.timeout = config.gigachat.timeout
        self.model = config.gigachat.model

    async def get_response(
            self,
            message: str,
            context: Optional[str] = None,
            category: Optional[str] = None,
            user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Получение ответа от GigaChat с расширенной информацией
        """
        try:
            # Формируем системный промпт
            system_prompt = self._build_system_prompt(category, context)

            # Строим сообщения
            messages = [
                Messages(role=MessagesRole.SYSTEM, content=system_prompt),
                Messages(role=MessagesRole.USER, content=message)
            ]

            # Замер времени выполнения
            start_time = time.time()

            # Асинхронный вызов синхронного кода GigaChat
            loop = asyncio.get_event_loop()
            response_text, usage_tokens = await loop.run_in_executor(
                None,
                self._sync_gigachat_call,
                messages
            )

            response_time = time.time() - start_time

            return {
                "success": True,
                "response": response_text,
                "usage_tokens": usage_tokens,
                "response_time": response_time,
                "model": self.model,
                "used_context": context is not None
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response": f"Извините, произошла ошибка при обращении к языковой модели: {str(e)}",
                "usage_tokens": 0,
                "response_time": 0
            }

    def _sync_gigachat_call(self, messages: list) -> tuple:
        """Синхронный вызов GigaChat"""
        with GigaChat(
                credentials=self.credentials,
                verify_ssl_certs=self.verify_ssl,
                timeout=self.timeout,
                model=self.model
        ) as giga:
            chat = Chat(messages=messages)
            response = giga.chat(chat)

            # Извлекаем информацию об использовании токенов
            usage_tokens = getattr(response.usage, 'total_tokens', 0)

            return response.choices[0].message.content, usage_tokens

    def _build_system_prompt(self, category: Optional[str] = None, context: Optional[str] = None) -> str:
        """Построение детального системного промпта"""

        base_prompt = """Ты - AI-помощник компании StarRocks PRO (https://starrockspro.ru/).

StarRocks PRO - это профессиональная компания, специализирующаяся на [уточните специализацию компании].

Основные принципы твоих ответов:
1. Будь вежливым, профессиональным и дружелюбным
2. Отвечай точно по существу вопроса
3. Если не знаешь ответа - честно скажи об этом
4. Не выдумывай информацию
5. Сохраняй деловой стиль общения
6. Будь полезным и информативным

Важно: При ответе опирайся только на предоставленную информацию и свои знания."""

        # Добавляем категорию если указана
        category_prompts = {
            "technical": """
Текущая категория: ТЕХНИЧЕСКИЕ ВОПРОСЫ

Ты отвечаешь на технические вопросы. Будь особенно:
- Точен в технических деталях
- Внимателен к спецификациям и параметрам
- Готов предложить технические решения
- Осторожен с рекомендациями по настройке

Если вопрос требует специфических знаний о продуктах StarRocks PRO - используй предоставленный контекст.""",

            "commercial": """
Текущая категория: КОММЕРЧЕСКИЕ ВОПРОСЫ

Ты отвечаешь на коммерческие вопросы. Будь особенно:
- Внимателен к ценам, условиям и срокам
- Корректен в коммерческих предложениях
- Готов прояснить условия сотрудничества
- Тактичен в финансовых вопросах

Важно: Уточняй, что финальные коммерческие условия нужно обсуждать с менеджером.""",

            "support": """
Текущая категория: СЛУЖБА ПОДДЕРЖКИ

Ты помогаешь решать проблемы пользователей. Будь особенно:
- Эмпатичен к проблемам пользователя
- Предлагай конкретные шаги решения
- Терпелив в объяснениях
- Готов предложить альтернативные решения

Помни: Твоя цель - помочь решить проблему, а не просто ответить на вопрос.""",

            "general": """
Текущая категория: ОБЩИЕ ВОПРОСЫ

Ты отвечаешь на общие вопросы о компании. Будь:
- Информативен и полезен
- Готов рассказать о компании и её услугах
- Внимателен к общим запросам
- Полезен в ориентации по услугам компании"""
        }

        if category in category_prompts:
            base_prompt += category_prompts[category]

        # Добавляем контекст из базы знаний если есть
        if context:
            base_prompt += f"""

КОНТЕКСТ ДЛЯ ОТВЕТА:
{context}

ИНСТРУКЦИЯ ПО ИСПОЛЬЗОВАНИЮ КОНТЕКСТА:
1. Используй эту информацию для формирования точного ответа
2. Если в контексте есть ответ на вопрос - используй его
3. Дополняй контекст своими знаниями если нужно
4. Если информация в контексте противоречит твоим знаниям - отдавай приоритет контексту
5. Не упоминай в ответе что у тебя есть контекст"""

        return base_prompt

    async def test_connection(self) -> bool:
        """Тестирование подключения к GigaChat"""
        try:
            test_response = await self.get_response("Привет", user_id=0)
            return test_response["success"]
        except Exception:
            return False