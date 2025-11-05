"""
Роутеры обработчиков сообщений
"""

from .start import router as start_router
from .auth import router as auth_router
from .chat import router as chat_router
from .admin import router as admin_router
from .common import router as common_router

# Список всех роутеров для удобного импорта
routers = [
    start_router,
    auth_router,
    chat_router,
    common_router,
    admin_router  # Добавляем только если есть админы
]

__all__ = [
    'start_router',
    'auth_router',
    'chat_router',
    'admin_router',
    'common_router',
    'routers'
]