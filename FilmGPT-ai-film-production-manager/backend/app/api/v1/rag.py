from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models import KnowledgeDocument
from app.schemas import KnowledgeDocCreate, KnowledgeSearchResult
from app.services.rag.vector_store import RAGVectorStore

router = APIRouter()


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_knowledge_document(
    data: KnowledgeDocCreate,
    db: AsyncSession = Depends(get_db)
):
    store = RAGVectorStore(db)
    doc = await store.ingest_document(
        title=data.title,
        category=data.category,
        content=data.content,
        metadata=data.metadata_info
    )
    return {"message": "Document ingested successfully", "document_id": doc.id, "title": doc.title}


@router.post("/search", response_model=List[KnowledgeSearchResult])
async def search_knowledge(
    query: str,
    category: Optional[str] = None,
    top_k: int = 4,
    db: AsyncSession = Depends(get_db)
):
    store = RAGVectorStore(db)
    results = await store.search(query=query, top_k=top_k, category_filter=category)
    return results


@router.post("/seed")
async def seed_knowledge_base(db: AsyncSession = Depends(get_db)):
    store = RAGVectorStore(db)
    count = await store.seed_default_knowledge()
    return {"message": "Knowledge base seeded", "documents_count": count}


@router.get("/documents")
async def list_knowledge_documents(db: AsyncSession = Depends(get_db)):
    stmt = select(KnowledgeDocument)
    docs = (await db.execute(stmt)).scalars().all()
    return [{"id": d.id, "title": d.title, "category": d.category, "created_at": d.created_at} for d in docs]
