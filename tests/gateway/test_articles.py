import uuid
import pytest
from datetime import datetime
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock, patch

API_KEY = "dev-secret-key"
HEADERS = {"X-API-Key": API_KEY}


def make_mock_article(**kwargs):
    article = MagicMock()
    article.id = kwargs.get("id", uuid.uuid4())
    article.title = kwargs.get("title", "Test Title")
    article.slug = kwargs.get("slug", "test-title")
    article.status = kwargs.get("status", "draft")
    article.seo_score = kwargs.get("seo_score", None)
    article.quality_score = kwargs.get("quality_score", None)
    article.published_at = kwargs.get("published_at", None)
    article.created_at = kwargs.get("created_at", datetime.utcnow())
    return article


@pytest.mark.asyncio
async def test_list_articles_returns_empty(client: AsyncClient):
    with patch("services.gateway.routers.articles.select_articles", new_callable=AsyncMock) as mock_sel:
        mock_sel.return_value = []
        response = await client.get("/articles", headers=HEADERS)
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_create_article_returns_201(client: AsyncClient):
    mock_article = make_mock_article()
    with patch("services.gateway.routers.articles.insert_article", new_callable=AsyncMock) as mock_ins:
        mock_ins.return_value = mock_article
        payload = {"title": "Test Title", "slug": "test-title", "content": "Some content"}
        response = await client.post("/articles", json=payload, headers=HEADERS)
    assert response.status_code == 201
    data = response.json()
    assert data["slug"] == "test-title"


@pytest.mark.asyncio
async def test_create_article_without_auth_returns_401(client: AsyncClient):
    payload = {"title": "Test", "slug": "test", "content": "content"}
    response = await client.post("/articles", json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_article_not_found_returns_404(client: AsyncClient):
    with patch("services.gateway.routers.articles.get_article_by_id", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = None
        response = await client.get(f"/articles/{uuid.uuid4()}", headers=HEADERS)
    assert response.status_code == 404
