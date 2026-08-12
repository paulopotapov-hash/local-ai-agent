"""Ferramenta de leitura web — apenas GET, apenas http/https, com limites de tamanho."""
from __future__ import annotations

from urllib.parse import urlparse

import requests

MAX_RESPONSE_BYTES = 300_000
TIMEOUT_SECONDS = 10
ALLOWED_SCHEMES = {"http", "https"}


def fetch_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ALLOWED_SCHEMES:
        return f"Erro: esquema '{parsed.scheme}' não permitido. Só http/https."
    if not parsed.netloc:
        return "Erro: URL inválido."

    try:
        response = requests.get(
            url,
            timeout=TIMEOUT_SECONDS,
            headers={"User-Agent": "local-ai-agent/1.0"},
            stream=True,
        )
        response.raise_for_status()
        content = response.raw.read(MAX_RESPONSE_BYTES + 1, decode_content=True)
        if len(content) > MAX_RESPONSE_BYTES:
            content = content[:MAX_RESPONSE_BYTES]
            truncated_note = "\n\n[conteúdo truncado — excedeu o limite de tamanho]"
        else:
            truncated_note = ""
        return content.decode("utf-8", errors="replace") + truncated_note
    except requests.exceptions.Timeout:
        return f"Erro: pedido a '{url}' excedeu o timeout de {TIMEOUT_SECONDS}s."
    except requests.exceptions.RequestException as e:
        return f"Erro ao aceder a '{url}': {e}"
