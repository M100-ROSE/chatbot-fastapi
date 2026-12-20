# Chatbot de Suporte Técnico — FastAPI + OpenAI

Microsserviço de chat que responde perguntas de suporte usando a API da OpenAI (GPT-4o-mini).

## Stack
- Python (FastAPI)
- OpenAI SDK
- PostgreSQL (histórico de conversas, opcional)
- Docker

## Estrutura
```
app/
├── main.py            # FastAPI endpoints (/chat, /history)
├── openai_client.py   # Wrapper da API da OpenAI
└── db.py              # Conexão com PostgreSQL
```

## Como rodar
```bash
pip install fastapi uvicorn openai
uvicorn app.main:app --reload
```

Acesse `http://localhost:8000/docs` para testar o endpoint `/chat`.

## Licença
MIT