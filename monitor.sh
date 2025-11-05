#!/bin/bash

echo "📊 StarRocks PRO Bot Monitoring"
echo "================================"

# Статус контейнеров
echo "🐳 Container Status:"
docker-compose ps

echo ""

# Использование ресурсов
echo "💾 Resource Usage:"
docker stats --no-stream $(docker-compose ps -q)

echo ""

# Логи последних ошибок
echo "🚨 Recent Errors:"
docker-compose logs bot --tail=50 | grep -i error || echo "No errors found"

echo ""

# Статистика БД
echo "🗄 Database Stats:"
docker-compose exec postgres psql -U starrocks -d starrocks_bot -c "
SELECT 
    (SELECT COUNT(*) FROM users) as total_users,
    (SELECT COUNT(*) FROM users WHERE is_active = true) as active_users,
    (SELECT COUNT(*) FROM chat_history) as total_messages,
    (SELECT COUNT(*) FROM auth_tokens) as total_tokens;
"