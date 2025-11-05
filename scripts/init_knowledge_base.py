import asyncio
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.knowledge_base import KnowledgeBaseService


def load_documents_from_folder(folder_path: str):
    """Загрузка документов из папки"""
    documents = []
    metadatas = []
    document_names = []

    supported_extensions = ['.txt', '.pdf', '.docx', '.md']

    for filename in os.listdir(folder_path):
        file_ext = os.path.splitext(filename)[1].lower()
        if file_ext in supported_extensions:
            filepath = os.path.join(folder_path, filename)

            try:
                if file_ext == '.txt':
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                elif file_ext == '.pdf':
                    # Для PDF потребуется дополнительная библиотека
                    content = f"PDF файл: {filename}"
                    # Реализовать парсинг PDF с помощью PyPDF2 или pdfplumber
                elif file_ext == '.docx':
                    # Для DOCX потребуется python-docx
                    content = f"DOCX файл: {filename}"
                    # Реализовать парсинг DOCX
                else:
                    content = f"Файл: {filename}"

                # Разбиваем на чанки
                chunks = split_into_chunks(content, chunk_size=1000, overlap=200)

                for i, chunk in enumerate(chunks):
                    documents.append(chunk)
                    metadatas.append({
                        "filename": filename,
                        "chunk_index": i,
                        "total_chunks": len(chunks),
                        "file_type": file_ext,
                        "category": "general"  # Можно определить по имени файла или содержимому
                    })
                    document_names.append(f"{filename}_chunk_{i}")

            except Exception as e:
                print(f"❌ Ошибка при обработке файла {filename}: {e}")

    return documents, metadatas, document_names


def split_into_chunks(text: str, chunk_size: int = 1000, overlap: int = 200) -> list:
    """Разбивает текст на перекрывающиеся чанки"""
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        # Ищем границу предложения для лучшего разделения
        if end < len(text):
            last_period = chunk.rfind('.')
            last_newline = chunk.rfind('\n')
            split_pos = max(last_period, last_newline)

            if split_pos != -1 and split_pos > chunk_size * 0.5:
                chunk = chunk[:split_pos + 1]
                end = start + len(chunk)

        chunks.append(chunk.strip())
        start = end - overlap  # Перекрытие для контекста

    return chunks


async def main():
    """Основная функция инициализации базы знаний"""
    print("🚀 Инициализация базы знаний StarRocks PRO...")

    # Инициализация сервиса
    kb_service = KnowledgeBaseService()

    # Путь к документам
    docs_folder = "src/kb_data/raw"

    if not os.path.exists(docs_folder):
        print(f"📁 Создаю директорию для документов: {docs_folder}")
        os.makedirs(docs_folder, exist_ok=True)
        print("✅ Директория создана")
        print("💡 Поместите документы в папку src/kb_data/raw и запустите скрипт снова")
        return

    # Загрузка документов
    print("📥 Загрузка документов...")
    documents, metadatas, document_names = load_documents_from_folder(docs_folder)

    if not documents:
        print("❌ Документы не найдены в папке src/kb_data/raw")
        print("💡 Добавьте файлы в форматах: .txt, .pdf, .docx, .md")
        return

    print(f"📊 Найдено документов: {len(set([m['filename'] for m in metadatas]))}")
    print(f"📝 Всего чанков: {len(documents)}")

    # Добавление в базу знаний
    print("🗃 Добавление в базу знаний...")
    result = kb_service.add_documents(documents, metadatas, document_names)

    if "error" in result:
        print(f"❌ Ошибка: {result['error']}")
    else:
        print(f"✅ Успешно добавлено: {result['added']} чанков")
        print(f"📚 Всего в базе: {result['total_documents']} документов")

    # Статистика
    stats = kb_service.get_collection_stats()
    print(f"📊 Статистика базы знаний: {stats}")


if __name__ == "__main__":
    asyncio.run(main())