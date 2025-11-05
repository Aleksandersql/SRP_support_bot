from aiogram import Router, types
from aiogram.fsm.context import FSMContext

from src.utils.keyboards import get_main_menu_keyboard

router = Router()

@router.message(lambda message: message.text == "ℹ️ О компании")
async def about_company(message: types.Message):
    """Информация о компании"""
    about_text = (
        "🏢 <b>StarRocks PRO</b>\n\n"
        "🌟 <b>Профессиональные решения для вашего бизнеса</b>\n\n"
        "🔗 <b>Наш сайт:</b> https://starrockspro.ru/\n\n"
        "💼 <b>Основные направления:</b>\n"
        "• [Основное направление 1]\n"
        "• [Основное направление 2]\n" 
        "• [Основное направление 3]\n\n"
        "🎯 <b>Наша миссия:</b>\n"
        "Предоставлять профессиональные решения, которые помогают нашим клиентам "
        "достигать их бизнес-целей с максимальной эффективностью.\n\n"
        "🤖 <b>О этом боте:</b>\n"
        "Этот AI-помощник создан для быстрого и точного ответа на ваши вопросы "
        "с использованием передовых технологий искусственного интеллекта и "
        "обширной базы знаний компании."
    )
    await message.answer(about_text)

@router.message(lambda message: message.text == "📞 Контакты")
async def contacts(message: types.Message):
    """Контактная информация"""
    contacts_text = (
        "📞 <b>Контакты StarRocks PRO</b>\n\n"
        "💼 <b>Основной телефон:</b>\n+7 (XXX) XXX-XX-XX\n\n"
        "📧 <b>Email:</b>\ninfo@starrockspro.ru\n\n"
        "🌐 <b>Сайт:</b>\nhttps://starrockspro.ru/\n\n"
        "📍 <b>Адрес:</b>\n[Юридический адрес компании]\n\n"
        "🕒 <b>Время работы:</b>\n"
        "Пн-Пт: 9:00-18:00\n"
        "Сб-Вс: выходной\n\n"
        "💬 <b>Для технической поддержки</b> используйте раздел 🆘 Поддержка в боте"
    )
    await message.answer(contacts_text)

@router.message(lambda message: message.text == "🆘 Поддержка")
async def support(message: types.Message, state: FSMContext):
    """Поддержка"""
    support_text = (
        "🆘 <b>Служба поддержки</b>\n\n"
        "📞 <b>Телефон поддержки:</b>\n+7 (XXX) XXX-XX-XX\n\n"
        "📧 <b>Email поддержки:</b>\nsupport@starrockspro.ru\n\n"
        "🕒 <b>Время работы поддержки:</b>\n"
        "Пн-Пт: 9:00-21:00\n"
        "Сб-Вс: 10:00-18:00\n\n"
        "💬 <b>Чат поддержки:</b>\n[Ссылка на чат поддержки]\n\n"
        "🚨 <b>Экстренные случаи:</b>\n"
        "Для срочных технических проблем звоните по основному номеру\n\n"
        "📋 <b>Что приготовить перед обращением:</b>\n"
        "• Номер заказа/договора (если есть)\n"
        "• Подробное описание проблемы\n"
        "• Скриншоты или фото (если применимо)"
    )
    await message.answer(support_text)

@router.message(lambda message: message.text == "⬅️ В главное меню")
async def back_to_main_menu(message: types.Message, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    await message.answer(
        "Возвращаемся в главное меню",
        reply_markup=get_main_menu_keyboard()
    )