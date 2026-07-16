"""
Thin wrapper around Ollama (via LangChain) so agents never construct raw
HTTP calls themselves. Centralizing this makes it trivial to swap models
(Llama 3 <-> Qwen), add retries, or later point at a hosted endpoint.
"""
from __future__ import annotations

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings


class LlmClient:
    def __init__(self) -> None:
        self._model = ChatOllama(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
            temperature=0.2,  # low temperature: this is a security tool, not a creative one
        )

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4))
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        response = await self._model.ainvoke(messages)
        return response.content


llm_client = LlmClient()
