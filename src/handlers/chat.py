import asyncio
from aiogram import Router, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.gigachat import GigaChatService
from src.services.knowledge_base import KnowledgeBaseService
from src.services.auth import AuthService
from src.utils.states import ChatStates
from src.utils.keyboards import (
    get_categories_keyboard,
    get_back_keyboard,
    get_main_menu_keyboard,
    get_feedback_keyboard
)

router = Router()


@router.message(lambda message: message.text == "🎯 Задать вопрос")
async def start_chat(message: types.Message, state: FSMContext, db_session: AsyncSession):
    """Начало диалога - выбор категории"""
    auth_service = AuthService(db_session)

    if not await auth_service.is_user_active(message.from_user.id):
        await message.answer("❌ У вас нет доступа к этой функции.")
        return

    categories_text = (
        "🎯 <b>Выберите категорию вопроса</b>\n\n"
        "📋 <b>Доступные категории:</b>\n"
        "• 🔧 <b>Технические вопросы</b> - оборудование, настройки, технические характеристики\n"
        "• 💰 <b>Коммерческие вопросы</b> - цены, условия оплаты, договоры, коммерческие предложения\n"
        "• 🆘 <b>Поддержка</b> - проблемы, неисправности, помощь в использовании\n"
        "• 📋 <b>Общие вопросы</b> - информация о компании, услугах, контакты\n"
        "• 🎯 <b>Другая категория</b> - если ни одна категория не подходит\n\n"
        "💡 <b>Зачем нужны категории?</b>\n"
        "Категории помогают AI-помощнику давать более точные и релевантные ответы, "
        "используя соответствующую информацию из базы знаний."
    )

    await message.answer(categories_text, reply_markup=get_categories_keyboard())
    await state.set_state(ChatStates.choosing_category)


@router.message(ChatStates.choosing_category)
async def choose_category(message: types.Message, state: FSMContext):
    """Обработка выбора категории"""
    category_map = {
        "🔧 Технические вопросы": "technical",
        "💰 Коммерческие вопросы": "commercial",
        "🆘 Поддержка": "support",
        "📋 Общие вопросы": "general",
        "🎯 Другая категория": "other"
    }

    if message.text == "⬅️ Назад в меню":
        await message.answer("Возвращаемся в главное меню", reply_markup=get_main_menu_keyboard())
        await state.clear()
        return

    category = category_map.get(message.text)
    if category:
        category_display = message.text

        await state.update_data({
            "chosen_category": category,
            "category_display": category_display
        })

        question_prompt = (
            f"🎯 <b>Выбрана категория:</b> {category_display}\n\n"
            "📝 <b>Теперь введите ваш вопрос:</b>\n\n"
            "💡 <b>Советы для лучшего ответа:</b>\n"
            "• Будьте конкретны и подробны\n"
            "• Указывайте номера моделей если есть\n"
            "• Описывайте проблему шаг за шагом\n"
            "• Указывайте что уже пробовали сделать"
        )

        await message.answer(question_prompt, reply_markup=get_back_keyboard())
        await state.set_state(ChatStates.waiting_for_question)
    else:
        await message.answer(
            "❌ Пожалуйста, выберите категорию из предложенных вариантов:",
            reply_markup=get_categories_keyboard()
        )


@router.message(ChatStates.waiting_for_question)
async def process_question(message: types.Message, state: FSMContext, db_session: AsyncSession):
    """Обработка вопроса пользователя"""
    if message.text == "⬅️ Назад":
        await message.answer("Выберите категорию:", reply_markup=get_categories_keyboard())
        await state.set_state(ChatStates.choosing_category)
        return

    user_question = message.text.strip()

    if len(user_question) < 5:
        await message.answer(
            "❌ <b>Слишком короткий вопрос</b>\n\n"
            "Пожалуйста, опишите ваш вопрос более подробно, "
            "чтобы я мог дать точный и полезный ответ:",
            reply_markup=get_back_keyboard()
        )
        return

    # Получаем данные из состояния
    state_data = await state.get_data()
    category = state_data.get('chosen_category', 'general')
    category_display = state_data.get('category_display', 'Общие вопросы')

    # Показываем статус "печатает"
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        # Устанавливаем состояние обработки
        await state.set_state(ChatStates.processing_question)

        # Создаем сервисы
        kb_service = KnowledgeBaseService()
        giga_service = GigaChatService()
        auth_service = AuthService(db_session)

        # Ищем релевантную информацию в базе знаний
        context_search_text = await message.answer("🔍 <i>Ищу информацию в базе знаний...</i>")
        context = await kb_service.get_relevant_context(user_question, category)

        if context:
            await context_search_text.edit_text("✅ <i>Информация найдена, обрабатываю вопрос...</i>")
        else:
            await context_search_text.edit_text("💡 <i>Информация не найдена, использую общие знания...</i>")

        # Получаем ответ от GigaChat
        processing_msg = await message.answer("🤖 <i>Формирую ответ с помощью AI...</i>")

        response_data = await giga_service.get_response(
            message=user_question,
            context=context,
            category=category,
            user_id=message.from_user.id
        )

        # Обрабатываем ответ
        if response_data["success"]:
            response_text = response_data["response"]

            # Сохраняем в историю чата
            from src.database.models.chat import ChatHistory
            chat_history = ChatHistory(
                user_id=message.from_user.id,
                category=category_display,
                user_message=user_question,
                bot_response=response_text,
                used_knowledge_base=bool(context),
                gigachat_usage_tokens=response_data.get("usage_tokens"),
                gigachat_model=response_data.get("model"),
                gigachat_response_time=response_data.get("response_time")
            )
            db_session.add(chat_history)

            # Обновляем статистику пользователя
            user = await auth_service.get_user_by_telegram_id(message.from_user.id)
            if user:
                user.message_count += 1
                user.total_tokens_used += response_data.get("usage_tokens", 0)
                user.last_question = user_question

            await db_session.commit()

            # Удаляем сообщение о обработке
            await processing_msg.delete()

            # Форматируем финальный ответ
            response_header = (
                f"🎯 <b>Категория:</b> {category_display}\n"
                f"⏱ <b>Время ответа:</b> {response_data.get('response_time', 0):.1f}с\n"
                f"🧠 <b>Использована БЗ:</b> {'✅ Да' if context else '❌ Нет'}\n\n"
                f"💬 <b>Ответ:</b>\n{response_text}"
            )

        else:
            # Ошибка GigaChat
            await processing_msg.delete()
            response_header = f"❌ <b>Ошибка:</b>\n{response_data['response']}"

        # Отправляем ответ (разбиваем если слишком длинный)
        if len(response_header) > 4096:
            # Разбиваем на части
            chunks = [response_header[i:i + 4096] for i in range(0, len(response_header), 4096)]
            for i, chunk in enumerate(chunks):
                if i == 0:
                    await message.answer(chunk)
                else:
                    await message.answer(chunk)
        else:
            await message.answer(response_header)

        # Предлагаем оценить ответ или задать следующий вопрос
        feedback_prompt = (
            "\n\n📊 <b>Оцените качество ответа:</b>\n"
            "Это поможет нам улучшить работу бота!"
        )

        await message.answer(feedback_prompt, reply_markup=get_feedback_keyboard())
        await state.set_state(ChatStates.waiting_feedback)

    except Exception as e:
        await message.answer(
            "❌ <b>Произошла непредвиденная ошибка</b>\n\n"
            "Пожалуйста, попробуйте задать вопрос еще раз или обратитесь в поддержку.\n\n"
            f"<i>Техническая информация: {str(e)}</i>"
        )
        await state.set_state(ChatStates.choosing_category)


@router.message(ChatStates.waiting_feedback)
async def process_feedback(message: types.Message, state: FSMContext, db_session: AsyncSession):
    """Обработка反馈 от пользователя"""
    if message.text == "➡️ Следующий вопрос":
        await start_chat(message, state, db_session)
        return

    elif message.text.startswith("⭐"):
        # Оценка звездами
        rating_map = {"⭐ 1": 1, "⭐ 2": 2, "⭐ 3": 3, "⭐ 4": 4, "⭐ 5": 5}
        rating = rating_map.get(message.text, 0)

        if rating > 0:
            # Сохраняем оценку в последней записи чата
            from sqlalchemy import select
            from src.database.models.chat import ChatHistory

            result = await db_session.execute(
                select(ChatHistory)
                .where(ChatHistory.user_id == message.from_user.id)
                .order_by(ChatHistory.created_at.desc())
                .limit(1)
            )
            last_chat = result.scalar_one_or_none()

            if last_chat:
                last_chat.user_rating = rating
                await db_session.commit()

            await message.answer(
                f"✅ <b>Спасибо за оценку {rating}⭐!</b>\n\n"
                "Ваше мнение помогает нам стать лучше!",
                reply_markup=get_categories_keyboard()
            )
        else:
            await message.answer(
                "Пожалуйста, используйте кнопки для оценки:",
                reply_markup=get_feedback_keyboard()
            )

    elif message.text == "💬 Комментарий":
        await message.answer(
            "💬 <b>Напишите ваш комментарий или предложение:</b>\n\n"
            "Что нам улучшить в ответах? Что понравилось или не понравилось?",
            reply_markup=get_back_keyboard()
        )
        # Здесь можно добавить состояние для получения комментария

    else:
        await message.answer(
            "Выберите действие:",
            reply_markup=get_feedback_keyboard()
        )