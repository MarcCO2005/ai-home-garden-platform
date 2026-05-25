from __future__ import annotations
import os
from dataclasses import dataclass
from typing import Any
import openai
import anthropic
from shared.llm.retry import with_retry


@dataclass
class LLMResponse:
    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int


class LLMClient:
    """Unified async LLM client for OpenAI and Anthropic models."""

    def __init__(self) -> None:
        self._openai = openai.AsyncOpenAI(
            api_key=os.environ.get("OPENAI_API_KEY", "")
        )
        self._anthropic = anthropic.AsyncAnthropic(
            api_key=os.environ.get("ANTHROPIC_API_KEY", "")
        )

    @with_retry(max_attempts=3, base_delay=2.0)
    async def complete(
        self,
        model: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> LLMResponse:
        if model.startswith("claude"):
            return await self._complete_anthropic(model, messages, max_tokens, temperature)
        return await self._complete_openai(model, messages, max_tokens, temperature)

    async def _complete_openai(
        self,
        model: str,
        messages: list[dict[str, str]],
        max_tokens: int,
        temperature: float,
    ) -> LLMResponse:
        response = await self._openai.chat.completions.create(
            model=model,
            messages=messages,  # type: ignore
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=model,
            prompt_tokens=response.usage.prompt_tokens,
            completion_tokens=response.usage.completion_tokens,
        )

    async def _complete_anthropic(
        self,
        model: str,
        messages: list[dict[str, str]],
        max_tokens: int,
        temperature: float,
    ) -> LLMResponse:
        system_msgs = [m["content"] for m in messages if m["role"] == "system"]
        user_msgs = [m for m in messages if m["role"] != "system"]
        system = system_msgs[0] if system_msgs else None

        response = await self._anthropic.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=user_msgs,  # type: ignore
        )
        return LLMResponse(
            content=response.content[0].text,
            model=model,
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
        )
