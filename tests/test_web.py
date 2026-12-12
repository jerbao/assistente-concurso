"""A interface web é servida pela própria API, na mesma origem."""

from fastapi.testclient import TestClient

from api import app

cliente = TestClient(app)


def test_raiz_redireciona_para_interface():
    resposta = cliente.get("/", follow_redirects=False)
    assert resposta.status_code in (302, 307)
    assert resposta.headers["location"] == "/app/"


def test_interface_carrega_com_csp():
    resposta = cliente.get("/app/")
    assert resposta.status_code == 200
    assert "text/html" in resposta.headers["content-type"]
    assert "Meu Edital" in resposta.text
    assert "Content-Security-Policy" in resposta.text


def test_modulos_e_estilo_servidos():
    for caminho in ("/app/js/app.js", "/app/js/api.js", "/app/js/conversa.js", "/app/js/markdown.js", "/app/js/base.js", "/app/css/estilo.css"):
        resposta = cliente.get(caminho)
        assert resposta.status_code == 200, caminho


def test_arquivo_fora_da_pasta_web_nao_e_servido():
    resposta = cliente.get("/app/../api.py")
    assert resposta.status_code == 404 or "FastAPI(" not in resposta.text
