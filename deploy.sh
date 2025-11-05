#!/bin/bash

set -e

echo "🚀 Starting deployment of StarRocks PRO Bot..."

# Проверка переменных окружения
if [ ! -f .env.production ]; then
    echo "❌ .env.production file not found"
    exit 1
fi

# Копирование конфигурации
cp .env.production .env

# Остановка существующих контейнеров
echo "🛑 Stopping existing containers..."
docker-compose down

# Сборка образов
echo "🔨 Building images..."
docker-compose build

# Запуск сервисов
echo "🚀 Starting services..."
docker-compose up -d

# Ожидание запуска БД
echo "⏳ Waiting for database..."
sleep 10

# Проверка здоровья сервисов
echo "🔍 Checking services health..."
docker-compose ps

# Миграция базы данных
echo "📦 Running database migrations..."
docker-compose exec bot python -c "
from src.database.session import db_manager
from src.database.base import Base
import asyncio

async def migrate():
    await db_manager.init()
    print('✅ Database migration completed')

asyncio.run(migrate())
"

echo "✅ Deployment completed successfully!"
echo "📊 Check logs: docker-compose logs -f bot"