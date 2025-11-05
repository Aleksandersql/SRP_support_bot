import os
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Optional, Dict, Any
import hashlib
import json
from src.config.settings import config


class KnowledgeBaseService:
    def __init__(self):
        os.makedirs(config.knowledge_base.chroma_path, exist_ok=True)

        self.chroma_client = chromadb.PersistentClient(
            path=config.knowledge_base.chroma_path,
            settings=Settings(anonymized_telemetry=False)
        )

        # Загрузка модели для эмбеддингов
        self.embedding_model = SentenceTransformer(
            config.knowledge_base.embedding_model,
            device='cpu'  # Можно изменить на 'cuda' если есть GPU
        )

        # Получение или создание коллекции
        self.collection = self.chroma_client.get_or_create_collection(
            name="starrocks_knowledge",
            metadata={"description": "База знаний StarRocks PRO"}
        )

    def add_documents(
            self,
            documents: List[str],
            metadatas: List[dict] = None,
            document_names: List[str] = None
    ) -> Dict[str, Any]:
        """
        Добавление документов в базу знаний с расширенной информацией
        """
        if not documents:
            return {"added": 0, "error": "No documents provided"}

        try:
            # Генерируем ID для документов
            doc_ids = []
            for i, doc in enumerate(documents):
                doc_hash = hashlib.md5(doc.encode()).hexdigest()
                doc_name = document_names[i] if document_names else f"doc_{i}"
                doc_ids.append(f"{doc_name}_{doc_hash[:8]}")

            # Подготавливаем метаданные
            if metadatas is None:
                metadatas = [{} for _ in documents]

            # Добавляем временные метки в метаданные
            from datetime import datetime
            for metadata in metadatas:
                metadata["added_at"] = datetime.now().isoformat()

            # Добавляем документы в коллекцию
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=doc_ids
            )

            return {
                "added": len(documents),
                "document_ids": doc_ids,
                "total_documents": self.collection.count()
            }

        except Exception as e:
            return {"added": 0, "error": str(e)}

    def search_similar(
            self,
            query: str,
            category: Optional[str] = None,
            n_results: int = 3,
            score_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Поиск похожих документов с фильтрацией и оценкой релевантности
        """
        try:
            # Подготавливаем фильтр по категории
            where_filter = {"category": category} if category else None

            # Выполняем поиск
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where_filter,
                include=["documents", "metadatas", "distances"]
            )

            # Форматируем результаты
            formatted_results = []
            if results['documents']:
                for i, (doc, metadata, distance) in enumerate(zip(
                        results['documents'][0],
                        results['metadatas'][0],
                        results['distances'][0]
                )):
                    # Конвертируем расстояние в score (1 - distance для косинусного сходства)
                    score = 1 - distance

                    if score >= score_threshold:
                        formatted_results.append({
                            "document": doc,
                            "metadata": metadata,
                            "score": round(score, 3),
                            "rank": i + 1
                        })

            return formatted_results

        except Exception as e:
            print(f"Error in search_similar: {e}")
            return []

    async def get_relevant_context(
            self,
            query: str,
            category: Optional[str] = None,
            max_length: int = 2000
    ) -> Optional[str]:
        """
        Получение релевантного контекста с ограничением по длине
        """
        similar_docs = self.search_similar(query, category, n_results=5)

        if not similar_docs:
            return None

        # Сортируем по релевантности
        similar_docs.sort(key=lambda x: x["score"], reverse=True)

        # Собираем контекст пока не превысим max_length
        context_parts = []
        current_length = 0

        for doc_info in similar_docs:
            doc_text = doc_info["document"]
            doc_length = len(doc_text)

            if current_length + doc_length <= max_length:
                context_parts.append(doc_text)
                current_length += doc_length
            else:
                # Если документ слишком длинный, обрезаем его
                remaining_length = max_length - current_length
                if remaining_length > 100:  # Минимальная meaningful длина
                    context_parts.append(doc_text[:remaining_length] + "...")
                break

        context = "\n\n".join([f"[Источник {i + 1}] {text}"
                               for i, text in enumerate(context_parts)])

        return context

    def get_collection_stats(self) -> Dict[str, Any]:
        """Получение статистики коллекции"""
        try:
            count = self.collection.count()

            # Получаем sample документов для анализа
            sample_results = self.collection.get(limit=min(100, count))

            # Анализ метаданных
            categories = set()
            if sample_results['metadatas']:
                for metadata in sample_results['metadatas']:
                    if 'category' in metadata:
                        categories.add(metadata['category'])

            return {
                "total_documents": count,
                "categories": list(categories),
                "embedding_model": config.knowledge_base.embedding_model
            }
        except Exception as e:
            return {"error": str(e)}

    def delete_documents(self, document_ids: List[str]) -> Dict[str, Any]:
        """Удаление документов по ID"""
        try:
            self.collection.delete(ids=document_ids)
            return {"deleted": len(document_ids), "ids": document_ids}
        except Exception as e:
            return {"error": str(e)}

    def update_document(self, document_id: str, new_content: str, new_metadata: dict = None):
        """Обновление документа"""
        try:
            self.collection.update(
                ids=[document_id],
                documents=[new_content],
                metadatas=[new_metadata] if new_metadata else None
            )
            return {"success": True, "id": document_id}
        except Exception as e:
            return {"error": str(e)}