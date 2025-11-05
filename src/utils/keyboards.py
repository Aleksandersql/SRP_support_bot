from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo
)
from typing import List, Optional


def get_main_menu_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    """Главное меню с учетом прав пользователя"""
    keyboard = [
        [KeyboardButton(text="🎯 Задать вопрос")],
        [KeyboardButton(text="ℹ️ О компании"), KeyboardButton(text="📞 Контакты")],
        [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="🆘 Поддержка")]
    ]

    if is_admin:
        keyboard.append([KeyboardButton(text="👑 Админ панель")])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Выберите действие"
    )


def get_categories_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура выбора категорий"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔧 Технические вопросы")],
            [KeyboardButton(text="💰 Коммерческие вопросы")],
            [KeyboardButton(text="🆘 Поддержка"), KeyboardButton(text="📋 Общие вопросы")],
            [KeyboardButton(text="🎯 Другая категория")],
            [KeyboardButton(text="⬅️ Назад в меню")]
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите категорию вопроса"
    )


def get_admin_keyboard() -> ReplyKeyboardMarkup:
    """Панель администратора"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔑 Управление токенами"), KeyboardButton(text="👥 Пользователи")],
            [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="📚 База знаний")],
            [KeyboardButton(text="⚙️ Настройки"), KeyboardButton(text="⬅️ В главное меню")]
        ],
        resize_keyboard=True
    )


def get_tokens_management_keyboard() -> ReplyKeyboardMarkup:
    """Управление токенами"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Создать токен"), KeyboardButton(text="📋 Список токенов")],
            [KeyboardButton(text="🔍 Поиск токена"), KeyboardButton(text="🗑 Удалить токен")],
            [KeyboardButton(text="📈 Статистика токенов"), KeyboardButton(text="⬅️ В админку")]
        ],
        resize_keyboard=True
    )


def get_users_management_keyboard() -> ReplyKeyboardMarkup:
    """Управление пользователями"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Общая статистика"), KeyboardButton(text="👤 Поиск пользователя")],
            [KeyboardButton(text="✅ Активировать"), KeyboardButton(text="❌ Деактивировать")],
            [KeyboardButton(text="👑 Назначить админа"), KeyboardButton(text="⬅️ В админку")]
        ],
        resize_keyboard=True
    )


def get_knowledge_base_keyboard() -> ReplyKeyboardMarkup:
    """Управление базой знаний"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📤 Добавить документ"), KeyboardButton(text="🔍 Поиск в БЗ")],
            [KeyboardButton(text="📈 Статистика БЗ"), KeyboardButton(text="🧹 Очистка БЗ")],
            [KeyboardButton(text="⬅️ В админку")]
        ],
        resize_keyboard=True
    )


def get_back_keyboard() -> ReplyKeyboardMarkup:
    """Простая кнопка назад"""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="⬅️ Назад")]],
        resize_keyboard=True
    )


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Кнопка отмены"""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отмена")]],
        resize_keyboard=True
    )


def get_yes_no_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура Да/Нет"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Да"), KeyboardButton(text="❌ Нет")],
            [KeyboardButton(text="⬅️ Назад")]
        ],
        resize_keyboard=True
    )


def get_feedback_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура для оценки ответа"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⭐ 1"), KeyboardButton(text="⭐ 2"), KeyboardButton(text="⭐ 3")],
            [KeyboardButton(text="⭐ 4"), KeyboardButton(text="⭐ 5"), KeyboardButton(text="💬 Комментарий")],
            [KeyboardButton(text="➡️ Следующий вопрос")]
        ],
        resize_keyboard=True
    )


def get_token_duration_keyboard() -> InlineKeyboardMarkup:
    """Инлайн клавиатура для выбора срока действия токена"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="1 день", callback_data="token_duration_1"),
                InlineKeyboardButton(text="7 дней", callback_data="token_duration_7"),
                InlineKeyboardButton(text="30 дней", callback_data="token_duration_30")
            ],
            [
                InlineKeyboardButton(text="90 дней", callback_data="token_duration_90"),
                InlineKeyboardButton(text="365 дней", callback_data="token_duration_365"),
                InlineKeyboardButton(text="Бессрочно", callback_data="token_duration_0")
            ]
        ]
    )


def get_token_type_keyboard() -> InlineKeyboardMarkup:
    """Инлайн клавиатура для выбора типа токена"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔐 Однократный", callback_data="token_type_single"),
                InlineKeyboardButton(text="🔄 Многократный", callback_data="token_type_multi")
            ]
        ]
    )


def get_user_actions_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Инлайн клавиатура действий с пользователем"""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Активировать", callback_data=f"user_activate_{user_id}"),
                InlineKeyboardButton(text="❌ Деактивировать", callback_data=f"user_deactivate_{user_id}")
            ],
            [
                InlineKeyboardButton(text="👑 Сделать админом", callback_data=f"user_make_admin_{user_id}"),
                InlineKeyboardButton(text="👤 Убрать админа", callback_data=f"user_remove_admin_{user_id}")
            ],
            [
                InlineKeyboardButton(text="📊 Статистика", callback_data=f"user_stats_{user_id}"),
                InlineKeyboardButton(text("🗑 Удалить", callback_data=f"user_delete_{user_id}"))
            ]
        ]
    )


def get_pagination_keyboard(page: int, total_pages: int, prefix: str) -> InlineKeyboardMarkup:
    """Инлайн клавиатура для пагинации"""
    keyboard = []

    if page > 1:
        keyboard.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"{prefix}_page_{page - 1}"))

    keyboard.append(InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data=f"{prefix}_current"))

    if page < total_pages:
        keyboard.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"{prefix}_page_{page + 1}"))

    return InlineKeyboardMarkup(inline_keyboard=[keyboard])