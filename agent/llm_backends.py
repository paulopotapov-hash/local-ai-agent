"""
Abstração de backend LLM. O agente fala com esta interface, não sabe se por
trás está o Ollama a correr localmente ou a API da Anthropic — isto permite
correr o agente 100% offline/grátis (Ollama) ou com um modelo mais forte
quando disponível (Anthropic), sem tocar no resto do código.
"""
from __future__ import annotations

import os
from abc import ABC, abstractmethod


class LLMBackend(ABC):
    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Devolve a resposta em texto do modelo para o prompt dado."""


class OllamaBackend(LLMBackend):
    """Usa um modelo local via Ollama (http://localhost:11434 por omissão)."""

    def __init__(self, model: str = "llama3.1", host: str = "http://localhost:11434"):
        self.model = model
        self.host = host.rstrip("/")

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        import requests

        response = requests.post(
            f"{self.host}/api/generate",
            json={
                "model": self.model,
                "system": system_prompt,
                "prompt": user_prompt,
                "stream": False,
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()["response"]


class AnthropicBackend(LLMBackend):
    """Usa a API da Anthropic (Claude) — útil quando não há Ollama instalado."""

    def __init__(self, model: str = "claude-sonnet-4-6", api_key: str | None = None):
        self.model = model
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY não definida.")

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        from anthropic import Anthropic

        client = Anthropic(api_key=self.api_key)
        response = client.messages.create(
            model=self.model,
            max_tokens=1500,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return "".join(block.text for block in response.content if block.type == "text")


def build_backend(backend_name: str, model: str | None = None) -> LLMBackend:
    if backend_name == "ollama":
        return OllamaBackend(model=model or "llama3.1")
    if backend_name == "anthropic":
        return AnthropicBackend(model=model or "claude-sonnet-4-6")
    raise ValueError(f"Backend desconhecido: '{backend_name}'. Usa 'ollama' ou 'anthropic'.")
