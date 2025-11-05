from aiogram.fsm.state import State, StatesGroup


class AuthStates(StatesGroup):
    """Состояния для процесса аутентификации"""
    waiting_for_token = State()
    token_verified = State()


class ChatStates(StatesGroup):
    """Состояния для диалога с ботом"""
    choosing_category = State()
    waiting_for_question = State()
    processing_question = State()
    waiting_feedback = State()


class AdminStates(StatesGroup):
    """Состояния для административных функций"""
    waiting_token_duration = State()
    waiting_token_name = State()
    waiting_token_description = State()
    waiting_token_max_uses = State()
    waiting_user_id_for_token = State()

    # Управление базой знаний
    waiting_kb_document = State()
    waiting_kb_category = State()

    # Управление пользователями
    waiting_user_action = State()
    waiting_user_id = State()


class SupportStates(StatesGroup):
    """Состояния для службы поддержки"""
    waiting_support_message = State()
    waiting_contact_info = State()