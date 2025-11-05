#!/bin/bash

set -e

BACKUP_DIR="./backups"
DATE=$(date +%Y%m%d_%H%M%S)

echo "💾 Starting backup..."

# Создание директории для бэкапов
mkdir -p $BACKUP_DIR

# Бэкап PostgreSQL
echo "📦 Backing up PostgreSQL..."
docker-compose exec postgres pg_dump -U starrocks starrocks_bot > $BACKUP_DIR/db_backup_$DATE.sql

# Бэкап базы знаний
echo "📚 Backing up knowledge base..."
tar -czf $BACKUP_DIR/kb_backup_$DATE.tar.gz src/kb_data/

# Бэкап логов
echo "📝 Backing up logs..."
tar -czf $BACKUP_DIR/logs_backup_$DATE.tar.gz logs/

echo "✅ Backup completed: $BACKUP_DIR/backup_$DATE"