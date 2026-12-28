"""Integração com a API da OpenAI. A chave vem sempre de variável de ambiente."""
from __future__ import annotations

import os

from openai import OpenAI

DEFAULT_MODEL = "gpt-4o-mini"


def get_api_key() -> str | None:
    key = os.getenv("OPENAI_API_KEY")
    return key.strip() if key and key.strip() else None


def get_model() -> str:
    return os.getenv("OPENAI_MODEL", DEFAULT_MODEL)


def get_client() -> OpenAI:
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY não definida. Configure a variável de ambiente."
        )
    return OpenAI(api_key=api_key)


def gerar_resposta(messages: list[dict[str, str]]) -> str:
    """Envia as mensagens para a API da OpenAI e retorna o texto da resposta."""
    client = get_client()
    completion = client.chat.completions.create(
        model=get_model(),
        messages=messages,
    )
    return completion.choices[0].message.content or ""
