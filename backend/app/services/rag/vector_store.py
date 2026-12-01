import math
from typing import List, Dict, Any, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import KnowledgeDocument, KnowledgeChunk
from app.services.ai.factory import get_embedding_provider
from app.services.rag.seed_data import SAMPLE_KNOWLEDGE_DOCUMENTS


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return dot / (norm1 * norm2)


class RAGVectorStore:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding_provider = get_embedding_provider()

    async def ingest_document(self, title: str, category: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> KnowledgeDocument:
        doc = KnowledgeDocument(
            title=title,
            category=category,
            content=content,
            metadata_info=metadata or {}
        )
        self.db.add(doc)
        await self.db.flush()

        # Chunk document (simple sentence / paragraph chunker)
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [content]

        for idx, para in enumerate(paragraphs):
            embedding = await self.embedding_provider.generate_embedding(para)
            chunk = KnowledgeChunk(
                document_id=doc.id,
                chunk_index=idx,
                text=para,
                embedding=embedding,
                tags=[category.lower()]
            )
            self.db.add(chunk)

        await self.db.commit()
        await self.db.refresh(doc)
        return doc

    async def search(self, query: str, top_k: int = 4, category_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        query_vector = await self.embedding_provider.generate_embedding(query)

        # Query chunks with joined document
        stmt = select(KnowledgeChunk, KnowledgeDocument).join(
            KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id
        )
        result = await self.db.execute(stmt)
        rows = result.all()

        scored_results = []
        for chunk, doc in rows:
            if category_filter and doc.category.lower() != category_filter.lower():
                continue
            chunk_vector = chunk.embedding or []
            score = cosine_similarity(query_vector, chunk_vector)
            scored_results.append({
                "chunk_id": chunk.id,
                "document_id": doc.id,
                "title": doc.title,
                "category": doc.category,
                "text": chunk.text,
                "score": round(score, 4)
            })

        scored_results.sort(key=lambda x: x["score"], reverse=True)
        return scored_results[:top_k]

    async def seed_default_knowledge(self) -> int:
        # Check if already seeded
        stmt = select(KnowledgeDocument)
        res = await self.db.execute(stmt)
        existing = res.scalars().all()
        if len(existing) > 0:
            return len(existing)

        for doc_data in SAMPLE_KNOWLEDGE_DOCUMENTS:
            await self.ingest_document(
                title=doc_data["title"],
                category=doc_data["category"],
                content=doc_data["content"]
            )

        return len(SAMPLE_KNOWLEDGE_DOCUMENTS)
