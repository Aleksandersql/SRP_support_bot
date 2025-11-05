"""
Модуль для работы с базой данных
"""

from .base import Base
from .session import db_manager

__all__ = ['Base', 'db_manager']