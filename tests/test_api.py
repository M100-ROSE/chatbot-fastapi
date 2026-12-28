import atexit
import os
import shutil
import tempfile
from pathlib import Path

# Configura um banco temporário ANTES de importar a aplicação.
_tmp_path = Path(tempfile.mkdtemp(prefix="chatbot-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_path / 'test.db'}"
os.environ.pop("OPENAI_API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import db, openai_client  # noqa: E402
from app.main import app  # noqa: E402


def _limpar_tmp():
    # No Windows o arquivo SQLite só pode ser removido depois de fechar as conexões.
    db.engine.dispose()
    shutil.rmtree(_tmp_path, ignore_errors=True)


atexit.register(_limpar_tmp)


@pytest.fixture()
def client():
    db.Base.metadata.drop_all(bind=db.engine)
    db.Base.metadata.create_all(bind=db.engine)
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_chat_sem_chave_openai_retorna_503(client):
    resp = client.post("/chat", json={"message": "Olá"})
    assert resp.status_code == 503
    assert "OPENAI_API_KEY" in resp.json()["detail"]


def test_chat_com_openai_simulada_salva_historico(client, monkeypatch):
    chamadas = []

    def fake_gerar_resposta(messages):
        chamadas.append(messages)
        return "Resposta simulada"

    monkeypatch.setattr(openai_client, "gerar_resposta", fake_gerar_resposta)

    resp = client.post(
        "/chat",
        json={"message": "Preciso de ajuda", "conversation_id": "conv-1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["conversation_id"] == "conv-1"
    assert data["response"] == "Resposta simulada"

    historico = client.get(
        "/history", params={"conversation_id": "conv-1"}
    ).json()
    assert [m["role"] for m in historico] == ["user", "assistant"]
    assert historico[0]["content"] == "Preciso de ajuda"
    assert historico[1]["content"] == "Resposta simulada"

    # Segunda mensagem na mesma conversa envia o histórico para a OpenAI.
    resp2 = client.post(
        "/chat",
        json={"message": "Obrigado", "conversation_id": "conv-1"},
    )
    assert resp2.status_code == 200
    ultimas = chamadas[-1]
    assert len(ultimas) == 4  # system + 2 do histórico + nova mensagem
    assert ultimas[0]["role"] == "system"
    assert ultimas[1]["content"] == "Preciso de ajuda"
    assert ultimas[2]["content"] == "Resposta simulada"
    assert ultimas[3]["content"] == "Obrigado"


def test_chat_gera_conversation_id_quando_ausente(client, monkeypatch):
    monkeypatch.setattr(openai_client, "gerar_resposta", lambda messages: "ok")
    resp = client.post("/chat", json={"message": "oi"})
    assert resp.status_code == 200
    assert resp.json()["conversation_id"]


def test_chat_valida_mensagem_vazia(client, monkeypatch):
    monkeypatch.setattr(openai_client, "gerar_resposta", lambda messages: "ok")
    assert client.post("/chat", json={"message": "   "}).status_code == 422
    assert client.post("/chat", json={"message": ""}).status_code == 422


def test_history_sem_conversation_id_lista_todas(client, monkeypatch):
    monkeypatch.setattr(openai_client, "gerar_resposta", lambda messages: "ok")
    client.post("/chat", json={"message": "a", "conversation_id": "c1"})
    client.post("/chat", json={"message": "b", "conversation_id": "c2"})
    historico = client.get("/history").json()
    assert len(historico) == 4


def test_get_client_sem_chave_levanta_erro(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        openai_client.get_client()
