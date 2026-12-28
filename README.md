# Chatbot de Suporte Técnico — FastAPI + OpenAI

API com os endpoints `/chat` e `/history`, integração com a OpenAI via variável de ambiente e histórico de conversas persistido em banco (SQLite por padrão; PostgreSQL opcional).

## Stack

- Python + FastAPI + Uvicorn
- OpenAI SDK (`chat.completions`)
- SQLAlchemy (SQLite por padrão; PostgreSQL opcional via `DATABASE_URL`)
- Docker / Docker Compose

## Estrutura

```
app/
  __init__.py
  main.py            # FastAPI: /, /chat, /history
  openai_client.py   # integração com a OpenAI (chave via env)
  db.py              # modelos e persistência (SQLAlchemy)
tests/
  test_api.py        # testes com OpenAI simulada
requirements.txt
requirements-dev.txt
requirements-postgres.txt
Dockerfile
docker-compose.yml
.env.example
```

## Como rodar

```bash
# Dependências
python -m pip install -r requirements-dev.txt

# Configure a chave (ou crie um .env com base em .env.example)
# Linux/macOS:
export OPENAI_API_KEY="sua-chave"
# Windows (PowerShell):
$env:OPENAI_API_KEY="sua-chave"

# Suba a API
uvicorn app.main:app --reload
```

Acesse http://localhost:8000/docs para testar a API.

## Endpoints

### `POST /chat`

Corpo:

```json
{ "message": "Minha internet não conecta", "conversation_id": "opcional" }
```

Resposta:

```json
{ "conversation_id": "abc123", "response": "..." }
```

- Se `conversation_id` não for enviado, um novo é gerado.
- Envia o histórico da conversa + a nova mensagem para a OpenAI, com um prompt de sistema de suporte técnico.
- Salva a mensagem do usuário e a resposta do assistente no banco.
- Retorna `503` se `OPENAI_API_KEY` não estiver configurada e `502` para falhas da OpenAI.

### `GET /history`

- `GET /history?conversation_id=abc123` — mensagens da conversa em ordem.
- `GET /history` — mensagens de todas as conversas.
- Parâmetro opcional `limit` (padrão 200, máximo 1000).

Cada item retorna `id`, `conversation_id`, `role`, `content` e `created_at`.

## Banco de dados

- Padrão: SQLite em `./chatbot.db` (tabela `messages` criada automaticamente na inicialização).
- PostgreSQL opcional: defina `DATABASE_URL`, por exemplo:
  ```
  DATABASE_URL=postgresql://chatbot:chatbot@localhost:5432/chatbot
  ```
  e instale `pip install -r requirements-postgres.txt`.

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `OPENAI_API_KEY` | — | Chave da OpenAI (obrigatória para `/chat`) |
| `OPENAI_MODEL` | `gpt-4o-mini` | Modelo usado |
| `DATABASE_URL` | `sqlite:///./chatbot.db` | URL do banco (SQLite ou PostgreSQL) |

Nenhuma chave real está no código. Veja `.env.example`.

## Testes

```bash
python -m pytest tests/test_api.py -v
```

Os testes usam um banco SQLite temporário e **simulam a OpenAI** (sem gastar créditos).

## Docker

```bash
# SQLite (padrão)
docker compose up --build

# Com PostgreSQL opcional
docker compose --profile postgres up --build
# e defina DATABASE_URL=postgresql://chatbot:chatbot@postgres:5432/chatbot
```

A API fica em http://localhost:8000. Passe `OPENAI_API_KEY` pelo ambiente (arquivo `.env` ou `-e`).
