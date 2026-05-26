import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Article
from shared.schemas.article import ArticleCreate, ArticleRead, ArticleUpdate
from services.gateway.dependencies import get_db, require_api_key

router = APIRouter(prefix="/articles", tags=["articles"])


async def select_articles(db: AsyncSession) -> list[Article]:
    result = await db.execute(select(Article).order_by(Article.created_at.desc()))
    return list(result.scalars().all())


async def get_article_by_id(db: AsyncSession, article_id: uuid.UUID) -> Optional[Article]:
    result = await db.execute(select(Article).where(Article.id == article_id))
    return result.scalar_one_or_none()


async def insert_article(db: AsyncSession, data: ArticleCreate) -> Article:
    article = Article(**data.model_dump())
    db.add(article)
    await db.commit()
    await db.refresh(article)
    return article


@router.get("", response_model=list[ArticleRead], dependencies=[Depends(require_api_key)])
async def list_articles(db: AsyncSession = Depends(get_db)):
    return await select_articles(db)


@router.post("", response_model=ArticleRead, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_api_key)])
async def create_article(payload: ArticleCreate, db: AsyncSession = Depends(get_db)):
    return await insert_article(db, payload)


@router.get("/{article_id}", response_model=ArticleRead, dependencies=[Depends(require_api_key)])
async def get_article(article_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    article = await get_article_by_id(db, article_id)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    return article


@router.patch("/{article_id}", response_model=ArticleRead, dependencies=[Depends(require_api_key)])
async def update_article(article_id: uuid.UUID, payload: ArticleUpdate, db: AsyncSession = Depends(get_db)):
    article = await get_article_by_id(db, article_id)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(article, field, value)
    await db.commit()
    await db.refresh(article)
    return article


@router.delete("/{article_id}", status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(require_api_key)])
async def delete_article(article_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    article = await get_article_by_id(db, article_id)
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    await db.delete(article)
    await db.commit()
