"""API do chatbot de suporte: /chat e /history com histórico persistido em banco."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from . import db, openai_client

SYSTEM_PROMPT = (
    "Você é um assistente de suporte técnico. Responda de forma clara, objetiva e "
    "em português do Brasil."
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="Chatbot Suporte Técnico", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=64)


class ChatResponse(BaseModel):
    conversation_id: str
    response: str


class HistoryMessage(BaseModel):
    id: int
    conversation_id: str
    role: str
    content: str
    created_at: datetime


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    texto = req.message.strip()
    if not texto:
        raise HTTPException(status_code=422, detail="A mensagem não pode ser vazia.")

    conversation_id = (req.conversation_id or "").strip() or uuid.uuid4().hex

    historico = db.get_history(conversation_id)
    mensagens: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for msg in historico:
        mensagens.append({"role": msg.role, "content": msg.content})
    mensagens.append({"role": "user", "content": texto})

    try:
        resposta = openai_client.gerar_resposta(mensagens)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # falha da API externa
        raise HTTPException(
            status_code=502, detail=f"Erro ao chamar a API da OpenAI: {exc}"
        ) from exc

    db.add_message(conversation_id, "user", texto)
    db.add_message(conversation_id, "assistant", resposta)

    return ChatResponse(conversation_id=conversation_id, response=resposta)


@app.get("/history", response_model=list[HistoryMessage])
def history(
    conversation_id: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
):
    mensagens = db.get_history(conversation_id=conversation_id, limit=limit)
    return [
        HistoryMessage(
            id=m.id,
            conversation_id=m.conversation_id,
            role=m.role,
            content=m.content,
            created_at=m.created_at,
        )
        for m in mensagens
    ]
