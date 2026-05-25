import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from shared.llm.client import LLMClient, LLMResponse
from shared.llm.router import ModelRouter, TaskType
from shared.llm.retry import with_retry


def test_model_router_returns_correct_model_for_writing():
    router = ModelRouter()
    model = router.get_model(TaskType.WRITING)
    assert model == "gpt-4o"


def test_model_router_returns_correct_model_for_scoring():
    router = ModelRouter()
    model = router.get_model(TaskType.SCORING)
    assert model == "claude-opus-4-7"


def test_model_router_returns_correct_model_for_classification():
    router = ModelRouter()
    model = router.get_model(TaskType.CLASSIFICATION)
    assert model == "gpt-4o-mini"


@pytest.mark.asyncio
async def test_llm_client_complete_openai():
    with patch("shared.llm.client.openai.AsyncOpenAI") as mock_openai_cls:
        mock_client = AsyncMock()
        mock_openai_cls.return_value = mock_client

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Generated content"
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

        client = LLMClient()
        result = await client.complete(
            model="gpt-4o",
            messages=[{"role": "user", "content": "Write about tomatoes"}],
        )
        assert isinstance(result, LLMResponse)
        assert result.content == "Generated content"
        assert result.prompt_tokens == 100


@pytest.mark.asyncio
async def test_with_retry_retries_on_exception():
    call_count = 0

    @with_retry(max_attempts=3, base_delay=0.01)
    async def flaky_function():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise ValueError("Transient error")
        return "success"

    result = await flaky_function()
    assert result == "success"
    assert call_count == 3
