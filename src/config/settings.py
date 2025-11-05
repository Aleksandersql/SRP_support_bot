import os
from dataclasses import dataclass
from typing import List
from dotenv import load_dotenv

load_dotenv()  # Загружает переменные из файла .env

@dataclass
class DatabaseConfig:
    url: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/dbname")

@dataclass
class BotConfig:
    token: str = os.getenv("BOT_TOKEN")
    admin_ids: List[int] = list(map(int, os.getenv("ADMIN_IDS", "").split(",")))

@dataclass
class GigaChatConfig:
    credentials: str = os.getenv("GIGACHAT_CREDENTIALS")
    verify_ssl: bool = False  # Может потребоваться для корректной работы
    model: str = "GigaChat"   # Можно изменить на GigaChat-Pro или др. [citation:8]

@dataclass
class Config:
    db: DatabaseConfig = DatabaseConfig()
    bot: BotConfig = BotConfig()
    gigachat: GigaChatConfig = GigaChatConfig()

config = Config()