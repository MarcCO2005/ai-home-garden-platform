import uuid
from datetime import datetime
from typing import Optional
from shared.schemas.base import BaseSchema


class ArticleCreate(BaseSchema):
    title: str
    slug: str
    content: str
    status: str = "draft"


class ArticleRead(BaseSchema):
    id: uuid.UUID
    title: str
    slug: str
    status: str
    seo_score: Optional[float]
    quality_score: Optional[float]
    published_at: Optional[datetime]
    created_at: datetime


class ArticleUpdate(BaseSchema):
    title: Optional[str] = None
    content: Optional[str] = None
    status: Optional[str] = None
    seo_score: Optional[float] = None
    quality_score: Optional[float] = None
